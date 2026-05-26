# EasonRecommendation 项目工具入口
# 用法: make <target>

.PHONY: help install run migrate fetch classify static test check clean shell

# 默认目标：显示帮助
help:
	@echo "EasonRecommendation 项目工具"
	@echo ""
	@echo "  一键启动:"
	@echo "    make install   安装依赖"
	@echo "    make run       启动开发服务器"
	@echo ""
	@echo "  数据管理:"
	@echo "    make migrate   数据库迁移"
	@echo "    make fetch     抓取网易云歌曲数据"
	@echo "    make classify  风格标签分类"
	@echo "    make static    收集静态文件"
	@echo ""
	@echo "  验证:"
	@echo "    make test      运行测试"
	@echo "    make check     API 端点排查"
	@echo "    make shell     Django shell"
	@echo ""

# ========== 一键启动 ==========

install:
	pip install -r requirements.txt

run:
	python manage.py runserver

# ========== 数据管理 ==========

migrate:
	python manage.py makemigrations songs
	python manage.py migrate

fetch:
	python manage.py fetch_eason_songs

classify:
	python manage.py classify_styles

classify-clear:
	python manage.py classify_styles --clear

wordfreq:
	python manage.py generate_word_freq

static:
	python manage.py collectstatic --noinput

# ========== 验证 ==========

test:
	python -m pytest songs/ -v

check:
	python scripts/check_api.py

shell:
	python manage.py shell

# ========== 管理员 ==========

superuser:
	python manage.py createsuperuser

# ========== 全量初始化 ==========
# 首次部署：安装依赖 → 迁移 → 抓数据 → 分类 → 词频 → 静态文件

setup:
	pip install -r requirements.txt
	python manage.py makemigrations songs
	python manage.py migrate
	python manage.py fetch_eason_songs
	python manage.py generate_word_freq
	python manage.py collectstatic --noinput
	@echo "✅ 初始化完成，运行 make run 启动"
