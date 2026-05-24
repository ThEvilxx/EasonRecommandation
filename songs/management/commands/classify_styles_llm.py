import json
import re
import time
import os

from django.conf import settings
from django.core.management.base import BaseCommand
from songs.models import Song, StyleTag
from songs.llm_client import GeminiProvider, DeepSeekProvider, QwenProvider


# ========== 标签体系定义 ==========

TAG_TAXONOMY = {
    'emotion': {
        'label': '情感基调',
        'values': ['伤感/释怀', '温暖/治愈', '孤独/疏离', '癫狂/神经质', '戏谑/嘲讽', '虚无/淡然'],
        'rule': '选 1 个 primary，可选 1 个 secondary（与 primary 不同）。最核心的情绪基调。',
    },
    'theme': {
        'label': '主题题材',
        'values': ['爱情百态', '人生哲理/宿命', '社会观察/讽刺', '市井群像/小人物', '自我探索/心理学'],
        'rule': '可选 0-3 个。歌曲在唱什么内容。不确定就不选。',
    },
    'genre': {
        'label': '曲风倾向',
        'values': ['都市抒情', '英伦摇滚', '复古/电子', '百老汇/戏剧化', '不插电/民谣'],
        'rule': '可选 0-2 个。从歌词风格、歌名、专辑语境推断编曲倾向。不确定就不选。',
    },
}

LYRICIST_NAMES = {
    '林夕': ['林夕', '梦'],
    '黄伟文': ['黄伟文', 'Wyman', 'Wyman Wong'],
}

CANTONESE_PATTERNS = [
    '嘅', '唔', '咗', '啲', '喺', '冇', '佢', '哋', '嘢', '嚟',
    '攞', '揾', '睇', '谂', '嗌', '嬲', '瞓', '食', '饮', '倾',
]

METADATA_RE = re.compile(
    r'\[(?:作词|作曲|编曲|监制|制作人|填词|谱曲|改编|混音|录音|和声|OP|SP|来源|翻译)[^\]]*\]'
)
TIMESTAMP_RE = re.compile(r'\[\d{2}:\d{2}\.\d{2,3}\]')
LYRICIST_RE = re.compile(r'\]\s*(?:作词|填词)\s*[：:]\s*(\S[^\n]*)')

DEFAULT_BATCH_SIZE = 5
MAX_RETRIES = 3
RATE_LIMIT_SECONDS = 1.5


def clean_lyrics(text):
    """去除 LRC 时间戳和元数据标签"""
    text = TIMESTAMP_RE.sub('', text)
    text = METADATA_RE.sub('', text)
    return text.strip()


def detect_language(text):
    """检测语种：>=1 个粤语特征字 → 粤语，否则国语"""
    hits = sum(1 for p in CANTONESE_PATTERNS if p in text)
    return '粤语' if hits >= 1 else '国语'


def extract_lyricist(text):
    """从 LRC 元数据提取词人"""
    matches = LYRICIST_RE.findall(text)
    for m in matches:
        name = m.strip()
        for standard, aliases in LYRICIST_NAMES.items():
            if any(a in name for a in aliases):
                return standard
    return '其他'


def get_classify_provider():
    """根据环境变量创建分类专用的 LLM provider"""
    provider_name = getattr(settings, 'STYLE_CLASSIFY_PROVIDER', None) or os.environ.get('LLM_PROVIDER', 'deepseek')
    api_key = getattr(settings, 'STYLE_CLASSIFY_API_KEY', None) or os.environ.get('LLM_API_KEY', '')
    if not api_key:
        raise ValueError("STYLE_CLASSIFY_API_KEY or LLM_API_KEY is required")

    if provider_name == 'gemini':
        return GeminiProvider(api_key)
    elif provider_name == 'deepseek':
        return DeepSeekProvider(api_key)
    elif provider_name == 'qwen':
        return QwenProvider(api_key)
    else:
        raise ValueError(f"Unknown provider: {provider_name}")


def ensure_tags():
    """确保所有标签存在于数据库，返回 {category: {name: tag_obj}}"""
    tag_map = {}
    for category, info in TAG_TAXONOMY.items():
        tag_map[category] = {}
        for name in info['values']:
            tag, _ = StyleTag.objects.get_or_create(
                name=name,
                defaults={'category': category},
            )
            tag_map[category][name] = tag

    # 词人流派
    tag_map['lyricist'] = {}
    for name in ['林夕', '黄伟文', '其他']:
        tag, _ = StyleTag.objects.get_or_create(
            name=name,
            defaults={'category': 'lyricist'},
        )
        tag_map['lyricist'][name] = tag

    # 语种语境
    tag_map['language'] = {}
    for name in ['粤语', '国语']:
        tag, _ = StyleTag.objects.get_or_create(
            name=name,
            defaults={'category': 'language'},
        )
        tag_map['language'][name] = tag

    return tag_map


def build_system_prompt():
    """构建系统提示词"""
    parts = [
        "你是陈奕迅歌曲的风格分析专家。你的任务是根据歌词分析歌曲的情感基调、主题题材和曲风倾向。",
        "",
        "## 标签体系",
    ]
    for cat_key, info in TAG_TAXONOMY.items():
        parts.append(f"### {info['label']} ({cat_key})")
        parts.append(f"可选值: {', '.join(info['values'])}")
        parts.append(f"规则: {info['rule']}")
        parts.append("")

    parts.extend([
        "## 输出格式",
        "对每首歌输出一个 JSON 对象，包装在数组里：",
        "```json",
        "[{",
        '  "idx": 0,',
        '  "emotion_primary": "伤感/释怀",',
        '  "emotion_secondary": null,',
        '  "themes": ["爱情百态"],',
        '  "genres": ["都市抒情"]',
        "}]",
        "```",
        "- idx: 歌曲在输入中的序号（0-based）",
        "- emotion_secondary: 与 primary 不同才填，否则 null",
        "- themes: 数组，0-3 个值，没有把握就空数组 []",
        "- genres: 数组，0-2 个值，没有把握就空数组 []",
        "- 只输出 JSON，不要任何解释文字",
        "",
        "## 陈奕迅歌曲风格参考",
        "- 《浮夸》: emotion_primary=癫狂/神经质, themes=[社会观察/讽刺, 自我探索/心理学], genres=[英伦摇滚]",
        "- 《富士山下》: emotion_primary=伤感/释怀, themes=[爱情百态, 人生哲理/宿命], genres=[都市抒情]",
        "- 《陀飞轮》: emotion_primary=虚无/淡然, themes=[人生哲理/宿命], genres=[都市抒情]",
        "- 《谢谢侬》: emotion_primary=戏谑/嘲讽, themes=[市井群像/小人物], genres=[英伦摇滚]",
        "- 《好久不见》: emotion_primary=伤感/释怀, themes=[爱情百态], genres=[都市抒情]",
        "- 《陪你度过漫长岁月》: emotion_primary=温暖/治愈, themes=[爱情百态], genres=[都市抒情]",
        "- 《单车》: emotion_primary=温暖/治愈, themes=[市井群像/小人物], genres=[不插电/民谣]",
        "- 《沙龙》: emotion_primary=虚无/淡然, themes=[人生哲理/宿命], genres=[都市抒情]",
    ])

    return '\n'.join(parts)


def build_batch_message(songs_batch):
    """为一批歌曲构建用户消息"""
    parts = ["请分析以下歌曲：\n"]
    for i, song in enumerate(songs_batch):
        clean = clean_lyrics(song.lyrics_text)
        # 截断过长歌词（保留前 1200 字符，足够分析）
        if len(clean) > 1200:
            clean = clean[:1200] + '...'
        parts.append(f"--- 歌曲 {i} ---")
        parts.append(f"歌名: {song.name}")
        parts.append(f"专辑: {song.album.name if song.album else '未知'}")
        parts.append(f"歌词:\n{clean}")
        parts.append("")
    return '\n'.join(parts)


def parse_batch_response(content, batch_size):
    """解析 LLM 返回的 JSON 数组"""
    # 尝试提取 JSON 数组
    text = content.strip()
    # 移除可能的 markdown 代码块标记
    if text.startswith('```'):
        lines = text.split('\n')
        # 去掉第一行和最后一行
        if lines[0].startswith('```'):
            lines = lines[1:]
        if lines and lines[-1].strip() == '```':
            lines = lines[:-1]
        text = '\n'.join(lines)

    # 找到 JSON 数组
    start = text.find('[')
    end = text.rfind(']') + 1
    if start >= 0 and end > start:
        text = text[start:end]

    try:
        results = json.loads(text)
        if not isinstance(results, list):
            # 可能返回的是单个对象
            results = [results]
    except json.JSONDecodeError:
        # 尝试修复常见问题：末尾多余逗号、单引号等
        results = _fuzzy_parse(text)

    # 按 idx 建立映射
    parsed = {}
    for item in results:
        if isinstance(item, dict) and 'idx' in item:
            parsed[item['idx']] = item

    return parsed


def _fuzzy_parse(text):
    """容错解析，返回列表或空列表"""
    results = []
    # 尝试逐个提取对象
    depth = 0
    obj_start = -1
    for i, ch in enumerate(text):
        if ch == '{':
            if depth == 0:
                obj_start = i
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0 and obj_start >= 0:
                try:
                    obj = json.loads(text[obj_start:i+1])
                    results.append(obj)
                except json.JSONDecodeError:
                    pass
                obj_start = -1
    return results


class Command(BaseCommand):
    help = '使用 LLM 对歌词进行多维度风格分类'

    def add_arguments(self, parser):
        parser.add_argument('--clear', action='store_true', help='清除已有标签后重新分类')
        parser.add_argument('--dry-run', action='store_true', help='预览分类结果，不保存到数据库')
        parser.add_argument('--batch-size', type=int, default=DEFAULT_BATCH_SIZE, help=f'每批歌曲数 (默认 {DEFAULT_BATCH_SIZE})')
        parser.add_argument('--song-ids', type=str, help='指定歌曲 ID（逗号分隔），不指定则处理全部')
        parser.add_argument('--limit', type=int, help='最多处理 N 首歌（用于测试）')

    def handle(self, *args, **options):
        clear = options['clear']
        dry_run = options['dry_run']
        batch_size = options['batch_size']
        song_ids = options['song_ids']
        limit = options['limit']

        # 初始化
        tag_map = ensure_tags()
        # 清理旧标签（名称不在新标签体系中的孤立标签）
        all_new_names = set()
        for cat_tags in tag_map.values():
            all_new_names.update(cat_tags.keys())
        orphaned = StyleTag.objects.exclude(name__in=all_new_names)
        orphaned_count = orphaned.count()
        if orphaned_count:
            orphaned.delete()
            self.stdout.write(f'已清理 {orphaned_count} 个旧标签')
        self.stdout.write(f'标签体系已就绪: {sum(len(v) for v in tag_map.values())} 个标签')

        provider_name = getattr(settings, 'STYLE_CLASSIFY_PROVIDER', None) or os.environ.get('LLM_PROVIDER', 'deepseek')
        self.stdout.write(f'分类 Provider: {provider_name}')
        provider = get_classify_provider()

        # 查询歌曲
        qs = Song.objects.exclude(lyrics_text='')
        if song_ids:
            ids = [int(x.strip()) for x in song_ids.split(',')]
            qs = qs.filter(id__in=ids)
        if limit:
            qs = qs[:limit]
        songs = list(qs)

        total = len(songs)
        self.stdout.write(f'待分类歌曲: {total}')

        if clear and not dry_run:
            cleared = 0
            for song in songs:
                if song.style_tags.exists():
                    song.style_tags.clear()
                    cleared += 1
            self.stdout.write(f'已清除 {cleared} 首歌的标签')

        # 系统提示词
        system_prompt = build_system_prompt()

        classified = 0
        run_counts = {}  # 本次运行中每个标签被分配的歌曲数
        batches = [songs[i:i+batch_size] for i in range(0, total, batch_size)]

        for batch_idx, batch in enumerate(batches):
            batch_num = batch_idx + 1
            self.stdout.write(f'批次 {batch_num}/{len(batches)} ({len(batch)} 首歌)...', ending='')

            # 1. 非 LLM 维度：词人流派 + 语种
            non_llm_tags = {}
            for song in batch:
                # 语种：优先用 song.language（fetch 时从 romalrc 获取），fallback 到字符检测
                lang = song.language or detect_language(clean_lyrics(song.lyrics_text))
                non_llm_tags[song.id] = {
                    'lyricist': extract_lyricist(song.lyrics_text),
                    'language': lang,
                }

            # 2. LLM 分类
            user_message = build_batch_message(batch)

            llm_results = {}
            for attempt in range(MAX_RETRIES):
                try:
                    messages = [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message},
                    ]
                    resp = provider.chat(messages)
                    llm_results = parse_batch_response(resp.content, len(batch))
                    break
                except Exception as e:
                    self.stdout.write(f'  (重试 {attempt+1}: {e})')
                    if attempt < MAX_RETRIES - 1:
                        time.sleep(2 ** attempt)
                    else:
                        self.stderr.write(f'  批次 {batch_num} 失败: {e}')
                        llm_results = {}

            # 3. 合并结果并保存
            for i, song in enumerate(batch):
                llm = llm_results.get(i, {})
                nlt = non_llm_tags.get(song.id, {})

                tags_to_assign = []

                # 情感基调 (LLM)
                ep = llm.get('emotion_primary')
                es = llm.get('emotion_secondary')
                if ep and ep in tag_map['emotion']:
                    tags_to_assign.append(tag_map['emotion'][ep])
                if es and es != ep and es in tag_map['emotion']:
                    tags_to_assign.append(tag_map['emotion'][es])

                # 主题题材 (LLM)
                themes = llm.get('themes', [])
                for t in themes:
                    if t in tag_map['theme']:
                        tags_to_assign.append(tag_map['theme'][t])

                # 曲风倾向 (LLM)
                genres = llm.get('genres', [])
                for g in genres:
                    if g in tag_map['genre']:
                        tags_to_assign.append(tag_map['genre'][g])

                # 词人流派 (LRC 提取)
                lyricist = nlt.get('lyricist', '其他')
                tags_to_assign.append(tag_map['lyricist'][lyricist])

                # 语种 (字符检测)
                lang = nlt.get('language', '国语')
                tags_to_assign.append(tag_map['language'][lang])

                # 统计
                for t in tags_to_assign:
                    run_counts[t.name] = run_counts.get(t.name, 0) + 1

                if dry_run:
                    tag_names = [t.name for t in tags_to_assign]
                    self.stdout.write(f'  {song.name}: {tag_names}')
                else:
                    song.style_tags.add(*tags_to_assign)
                    classified += 1

            self.stdout.write(' OK')
            time.sleep(RATE_LIMIT_SECONDS)

        # 总结
        if dry_run:
            self.stdout.write(self.style.SUCCESS(f'[DRY RUN] 预览完成，共 {len(batches)} 批次'))
        else:
            self.stdout.write(self.style.SUCCESS(
                f'完成! {classified}/{total} 首歌已分类'
            ))

        # 覆盖率统计
        self.stdout.write('\n标签分布:')
        for cat_key in ['emotion', 'theme', 'genre', 'lyricist', 'language']:
            cat_tags = tag_map[cat_key]
            for name, tag in cat_tags.items():
                count = run_counts.get(name, 0) if dry_run else tag.songs.count()
                self.stdout.write(f'  [{TAG_TAXONOMY.get(cat_key, {}).get("label", cat_key)}] {name}: {count}')
