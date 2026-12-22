# -*- coding: utf-8 -*-
"""
inject_prd_ui.py — 智慧生物样本资源研究平台原型：注入「原型说明」入口（PRD 查看 / 下载 + 版本标注）

做四件事（幂等，可重复运行）：
  1. 在原型横向二级导航（#sidebar）右端追加「原型说明」块：
     原型版本 / PRD 版本 + 「查看 PRD 文档」「下载 PRD 文档」按钮
  2. 注入样式 <style id="prdUiCss">
  3. 注入脚本 <script id="prdPackJs">（tools/prd_pack.js + 挂载逻辑，走原生 DOM，不依赖 #menu/#app）
  4. 注入 <script id="prdPack" type="application/json"> 数据包（由 tools/build_prd_pack.py 生成）

用法：python3 tools/inject_prd_ui.py
用法（工作台布局）：python3 07_原型与PRD/tools/inject_prd_ui.py
"""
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
JS_PATH = os.path.join(HERE, 'prd_pack.js')

MARK_BEGIN = '<!-- PRD_UI_BEGIN -->'
MARK_END = '<!-- PRD_UI_END -->'

# 原型版本：与 原型版本迭代记录.md 的条目保持一致；pack 日期自动取 PRD 解析结果
PROTO_VERSION = 'V2.10'


def latest_proto():
    import glob
    files = [f for f in glob.glob(os.path.join(PROTO_DIR, PROTO_GLOB))
             if '初版' not in os.path.basename(f) and '备份' not in os.path.basename(f)]
    if not files:
        return None
    files.sort(key=os.path.getmtime)
    return files[-1]


def load_pack_meta(s):
    """从已注入的 prdPack 里读 version/date（没有则返回 None）"""
    import json
    start = '<script id="prdPack" type="application/json">'
    p0 = s.find(start)
    if p0 == -1:
        return None
    p1 = s.find('</script>', p0)
    if p1 == -1:
        return None
    try:
        return json.loads(s[p0 + len(start):p1])
    except Exception:
        return None


def main():
    proto = latest_proto()
    if not proto:
        print('找不到原型文件', file=sys.stderr)
        sys.exit(1)
    with open(proto, encoding='utf-8') as f:
        s = f.read()
    with open(JS_PATH, encoding='utf-8') as f:
        js = f.read()
    # 防护：内联脚本里出现 </script 或 <script 字样会提前闭合/重开标签，必须挡住
    low = js.lower()
    if '</script' in low or '<script' in low:
        print('prd_pack.js 内出现 script 标签字面量（内联后会破坏 HTML 解析），请改写注释或拆串', file=sys.stderr)
        sys.exit(1)

    pack = load_pack_meta(s) or {}
    prd_ver = pack.get('version') or '—'
    prd_date = pack.get('date') or '—'

    # ---------- 1. 侧栏块由 prd_pack.js 的 PRDPack.init() 挂载 ----------
    # （原型的 renderSidebar() 每次切模块都会重写 #sidebar 的 innerHTML，静态块会被冲掉，
    #   所以改为 JS 在每次渲染后追加，见 prd_pack.js 的 hook）

    # ---------- 2. 注入样式 ----------
    css = (
        '<style id="prdUiCss">'
        '.prd-box{margin-left:auto;display:flex;align-items:center;gap:6px;padding-left:14px;'
        'border-left:1px solid var(--border3);height:100%;min-height:44px;white-space:nowrap;}'
        '.prd-box-hd{font-size:12px;color:var(--text4);}'
        '.prd-badge{font-size:11px;line-height:1;padding:3px 7px;border-radius:10px;'
        'background:#eef4ff;color:#2b6cb0;border:1px solid #d6e4f8;font-weight:600;}'
        '.prd-badge-prd{background:#f5f3ff;color:#6d28d9;border-color:#e4dcfb;}'
        '.prd-btn{font-size:12px;line-height:1;padding:5px 9px;border-radius:6px;border:1px solid var(--border);'
        'background:#fff;color:#5b6472;cursor:pointer;font-family:inherit;transition:color .15s,border-color .15s,background .15s;}'
        '.prd-btn:hover{border-color:var(--blue);color:var(--blue);background:var(--blue-bg);}'
        '@media (max-width:1280px){.prd-box-hd{display:none;}}'
        '</style>'
    )
    if 'id="prdUiCss"' in s:
        s = re.sub(r'<style id="prdUiCss">.*?</style>', lambda m: css, s, count=1, flags=re.S)
    else:
        s = s.replace('</head>', css + '\n</head>', 1)

    # ---------- 3. 注入 JS ----------
    # biobank 没有 #app / doLogin / #menu；侧栏块是静态 HTML（<aside id="sidebar"> 内），
    # 只需要设置版本文字 + 兜底 toast。PRDPack.init() 已由 prd_pack.js 自行调用。
    tail = (
        "(function(){"
        "window.PRD_PROTO_VERSION='" + PROTO_VERSION + "';"
        "function show(){try{PRDPack.init();}catch(e){}}"
        "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',show);"
        "else show();"
        "var _t=window.toast;if(typeof _t==='function'&&!_t.__prd){window.toast=function(){var r=_t.apply(this,arguments);setTimeout(show,30);return r;};window.toast.__prd=true;}"
        "})();"
    )
    js_block = '<script id="prdPackJs">\n' + js + '\n' + tail + '\n</script>'
    if 'id="prdPackJs"' in s:
        s = re.sub(r'<script id="prdPackJs">.*?</script>', lambda m: js_block, s, count=1, flags=re.S)
    else:
        # 放在 </body> 前（用 rfind，避免插进内嵌 JSON 的 viewHtml 字符串里）
        pos = s.rfind('</body>')
        if pos == -1:
            print('未找到 </body>，放弃注入脚本', file=sys.stderr)
        else:
            s = s[:pos] + js_block + '\n' + s[pos:]

    with open(proto, 'w', encoding='utf-8') as f:
        f.write(s)
    print('注入完成：', os.path.basename(proto))


if __name__ == '__main__':
    main()
    print('下一步：python3 tools/build_prd_pack.py  生成 PRD 数据包')
