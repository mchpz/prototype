# -*- coding: utf-8 -*-
"""
build_prd_pack.py — 将 PRD 文档打包进 biobank 原型 HTML

做什么：
  把 07_原型与PRD/PRD/智慧生物样本资源研究平台_PRD_*.md 渲染成 HTML（供「查看 PRD」新窗口打开），
  把 md 原文（供「下载 PRD」）一并写入原型 HTML 末尾的
  <script id="prdPack" type="application/json">…</script>

用法：
  python3 tools/build_prd_pack.py

每次修改 PRD 或原型后跑一次即可（或直接跑 tools/sync_prd.sh）。

依赖：pip3 install markdown
"""
import base64
import glob
import html
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(HERE)
_GRANDPARENT = os.path.dirname(_PARENT)
# 三种布局都支持：
#   ① 原型仓库子目录  <repo>/biobank/{index.html, prd.md, tools/}
#   ② 工作台功能目录  <root>/07_原型与PRD/{原型/, PRD/, tools/}
#   ③ 独立仓库根      biobank/{prototype/index.html, prd/, tools/}
if os.path.basename(_PARENT) == '07_原型与PRD':
    ROOT, BASE = os.path.dirname(_GRANDPARENT), _PARENT
    PROTO_SUB, PRD_SUB, PROTOTYPE_ONLY, PRD_FLAT = '原型', 'PRD', False, False
elif os.path.isfile(os.path.join(_PARENT, 'index.html')):
    ROOT, BASE = _GRANDPARENT, _PARENT
    PROTO_SUB, PRD_SUB, PROTOTYPE_ONLY, PRD_FLAT = '', '', True, True
else:
    ROOT, BASE = _PARENT, _PARENT
    PROTO_SUB, PRD_SUB, PROTOTYPE_ONLY, PRD_FLAT = 'prototype', 'prd', True, False

PROTO_DIR = os.path.join(BASE, PROTO_SUB) if PROTO_SUB else BASE
PRD_DIR = os.path.join(BASE, PRD_SUB) if PRD_SUB else BASE
PROTO_GLOB = 'index.html' if PROTOTYPE_ONLY else '智慧生物样本资源研究平台_原型_*_V*.html'
PRD_GLOB = 'prd.md' if PRD_FLAT else '智慧生物样本资源研究平台_PRD_*.md'
PACK_ID = 'prdPack'
JS_PATH = os.path.join(HERE, 'prd_pack.js')
# ------------------------------

try:
    import markdown
except ImportError:
    print('缺少 markdown 库，请先执行：pip3 install markdown', file=sys.stderr)
    sys.exit(1)


def latest(pattern, folder, prefer=None):
    files = glob.glob(os.path.join(folder, pattern))
    files = [f for f in files if '初版' not in os.path.basename(f) and '备份' not in os.path.basename(f)]
    if prefer:
        hit = [f for f in files if prefer in os.path.basename(f)]
        if hit:
            files = hit
    if not files:
        return None
    files.sort(key=os.path.getmtime)
    return files[-1]


def parse_prd(md_path):
    """从 PRD markdown 里抽版本号 / 状态 / 日期 / 标题 / 文档状态表"""
    with open(md_path, encoding='utf-8') as f:
        text = f.read()
    title = ''
    m = re.search(r'^#\s+(.+)$', text, re.M)
    if m:
        title = m.group(1).strip()

    ver = ''
    m = re.search(r'\*\*版本\*\*\s*[：:]\s*[Vv]?(\d+(?:\.\d+)*)', text)
    if m:
        ver = m.group(1).strip()
    if not ver:
        # biobank PRD 的 1.1 信息表没有「**版本**：」字段，读「当前版本号 | V1.3」
        m = re.search(r'\|\s*当前版本号\s*\|\s*[Vv]?(\d+(?:\.\d+)*)', text)
        if m:
            ver = m.group(1).strip()
    if ver and not ver.upper().startswith('V'):
        ver = 'V' + ver
    if not ver:
        m = re.search(r'(V\d+(?:\.\d+)*)', os.path.basename(md_path))
        ver = m.group(1) if m else ''

    date = ''
    m = re.search(r'\*\*编制日期\*\*\s*[：:]\s*(\d{4}-\d{2}-\d{2})', text)
    if m:
        date = m.group(1)
    if not date:
        # 1.1 信息表：| 文档日期 | 2026-12-10 |（改版日期另见 1.3 本文档表）
        m = re.search(r'\|\s*文档日期\s*\|\s*(\d{4}-\d{2}-\d{2})', text)
        if m:
            date = m.group(1)
    if not date:
        m = re.search(r'(\d{4})(\d{2})(\d{2})', os.path.basename(md_path))
        date = f'{m.group(1)}-{m.group(2)}-{m.group(3)}' if m else ''

    status = ''
    m = re.search(r'\*\*状态\*\*\s*[：:]\s*(\S+)', text)
    if m:
        status = m.group(1)
    if not status:
        # 1.1 信息表：| 文档状态 | 评审中 |
        m = re.search(r'\|\s*文档状态\s*\|\s*(\S+)', text)
        if m:
            status = m.group(1)

    return {'title': title, 'version': ver, 'date': date, 'status': status, 'md': text}


def md_to_html(md_text, title):
    """markdown → 带样式的独立 HTML 文档（新窗口打开用）"""
    body = markdown.markdown(
        md_text,
        extensions=['tables', 'fenced_code', 'sane_lists', 'toc'],
        extension_configs={'toc': {'slugify': lambda v, s: re.sub(r'[^\w\u4e00-\u9fff]+', '-', v).strip('-') or 'sec'}},
    )
    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{html.escape(title)}</title>
<style>
  body {{ margin:0; background:#F5F7FA; color:#1F2D3D; font-family:"PingFang SC","Microsoft YaHei",system-ui,sans-serif; font-size:14px; line-height:1.85; }}
  .doc {{ max-width:980px; margin:0 auto; padding:40px 48px 80px; background:#fff; min-height:100vh; box-shadow:0 0 24px rgba(16,41,75,.08); }}
  .doc h1 {{ font-size:26px; margin:0 0 10px; padding-bottom:14px; border-bottom:2px solid #1B4B8F; }}
  .doc h2 {{ font-size:19px; margin:34px 0 10px; padding-left:10px; border-left:4px solid #1B4B8F; }}
  .doc h3 {{ font-size:15.5px; margin:22px 0 8px; color:#1B4B8F; }}
  .doc h4 {{ font-size:14px; margin:16px 0 6px; }}
  .doc p {{ margin:8px 0; }}
  .doc table {{ border-collapse:collapse; width:100%; margin:10px 0 14px; font-size:12.5px; }}
  .doc th, .doc td {{ border:1px solid #D8E0EA; padding:6px 9px; vertical-align:top; text-align:left; }}
  .doc th {{ background:#EEF4FB; font-weight:600; }}
  .doc code {{ background:#F0F4F9; padding:1px 5px; border-radius:4px; font-size:12px; }}
  .doc pre {{ background:#0F2544; color:#D6E4F5; padding:12px 14px; border-radius:8px; overflow:auto; font-size:12px; }}
  .doc blockquote {{ margin:10px 0; padding:8px 14px; border-left:3px solid #B8CFEA; background:#F7FAFD; color:#33517A; }}
  .doc hr {{ border:none; border-top:1px solid #E4E7ED; margin:22px 0; }}
  .doc a {{ color:#1B4B8F; }}
  @media print {{ .doc {{ box-shadow:none; }} }}
</style>
</head>
<body>
<article class="doc">
{body}
</article>
</body>
</html>'''


def build_pack():
    proto = latest(PROTO_GLOB, PROTO_DIR)
    prd = latest(PRD_GLOB, PRD_DIR)
    if not proto:
        print('找不到原型文件：', PROTO_DIR, PROTO_GLOB, file=sys.stderr)
        sys.exit(1)
    if not prd:
        print('找不到 PRD 文件：', PRD_DIR, PRD_GLOB, file=sys.stderr)
        sys.exit(1)

    meta = parse_prd(prd)
    view_html = md_to_html(meta['md'], meta['title'] or 'PRD')
    md_b64 = base64.b64encode(meta['md'].encode('utf-8')).decode('ascii')
    download_name = os.path.basename(prd)

    pack = {
        'title': meta['title'],
        'version': meta['version'],
        'date': meta['date'],
        'status': meta['status'],
        'fileName': download_name,
        'viewHtml': view_html,
        'mdBase64': md_b64,
    }
    json_str = json.dumps(pack, ensure_ascii=False)
    # 防止 JSON 里的 </script> 提前闭合标签：只转义 </script 与 <!--
    json_str = json_str.replace('</script', '<\\/script').replace('</SCRIPT', '<\\/SCRIPT')
    json_str = json_str.replace('<!--', '<\\!--')

    with open(proto, encoding='utf-8') as f:
        s = f.read()

    inject = f'<script id="{PACK_ID}" type="application/json">{json_str}</script>'
    start_tag = f'<script id="{PACK_ID}" type="application/json">'
    p0 = s.find(start_tag)
    if p0 != -1:
        p1 = s.find('</script>', p0)
        if p1 != -1:
            s = s[:p0] + inject + s[p1 + len('</script>'):]
            action = '替换'
        else:
            print('警告：prdPack 块未闭合，放弃', file=sys.stderr); sys.exit(1)
    else:
        pos = s.rfind('</body>')
        if pos == -1:
            print('警告：未找到 </body>，放弃', file=sys.stderr); sys.exit(1)
        s = s[:pos] + inject + '\n' + s[pos:]
        action = '注入'

    with open(proto, 'w', encoding='utf-8') as f:
        f.write(s)

    print(f'[{action}] {os.path.basename(proto)}')
    print(f'  PRD: {os.path.basename(prd)}  →  {meta["version"]} · {meta["date"]} · {meta["status"]}')
    print(f'  包大小: viewHtml={len(view_html):,} 字节, mdBase64={len(md_b64):,} 字节')


if __name__ == '__main__':
    build_pack()
