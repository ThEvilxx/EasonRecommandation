#!/bin/bash
# 一键验证脚本 — 启动服务器 → 运行 API 检查 → 输出报告
# 用法: bash scripts/verify.sh [base_url]
set -e

BASE="${1:-http://localhost:8000}"

# 检查服务器是否在运行
echo "🔍 检查服务器: $BASE"
if curl -s -o /dev/null -w "%{http_code}" "$BASE/api/songs/" | grep -q "200"; then
    echo "  ✅ 服务器在线"
else
    echo "  ⚠️  服务器未响应，请先运行 make run"
    exit 1
fi

# 运行 API 检查
echo ""
python scripts/check_api.py "$BASE"
echo ""

# 静态文件检查
echo "📦 静态文件检查"
STATIC_DIR="staticfiles"
if [ -d "$STATIC_DIR" ] && [ "$(ls -A $STATIC_DIR 2>/dev/null)" ]; then
    echo "  ✅ staticfiles/ 存在 ($(find $STATIC_DIR -type f | wc -l) files)"
else
    echo "  ⚠️  staticfiles/ 为空或不存在，运行 make static"
fi

echo ""
echo "✅ 验证完成"
