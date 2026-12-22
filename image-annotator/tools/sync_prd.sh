#!/usr/bin/env bash
# 一键把最新 PRD 重新打包进原型（改完 PRD 后执行）
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
python3 "$DIR/inject_prd_ui.py"      # 保证侧栏入口 / 样式 / prd_pack.js 是最新的
python3 "$DIR/build_prd_pack.py"     # 重新生成 prdPack JSON（version/date 自动从 PRD 解析）
echo "完成：原型已同步最新 PRD"
