# -*- coding: utf-8 -*-
"""
inject_prd_ui.py — 把 PRD 入口（原型说明组）注入原型 HTML

做两件事：
  1. 把 tools/prd_pack.js 内联进原型 <script>（幂等：已有则替换）
  2. 在侧栏 .menu 之前加一个「原型说明」固定块（查看 PRD / 下载 PRD / 版本时间），
     不依赖 renderMenu 是否重写 #menu，保证入口始终可见

用法：python3 tools/inject_prd_ui.py
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(HERE)
_GRANDPARENT = os.path.dirname(_PARENT)
# 三种布局都支持：
#   ① 原型仓库子目录  <repo>/image-annotator/{index.html, prd.md, tools/}
#   ② 工作台功能目录  <root>/07_原型与PRD/{原型/, PRD/, tools/}
#   ③ 独立仓库根      image-annotator/{prototype/index.html, prd/, tools/}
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
PROTO_GLOB = 'index.html' if PROTOTYPE_ONLY else '医学影像数据标注平台_原型_*_V*.html'
PRD_GLOB = 'prd.md' if PRD_FLAT else '标注平台_PRD_*.md'
JS_PATH = os.path.join(HERE, 'prd_pack.js')

MARK_BEGIN = '<!-- PRD_UI_BEGIN -->'
MARK_END = '<!-- PRD_UI_END -->'


def latest_proto():
    import glob
    files = [f for f in glob.glob(os.path.join(PROTO_DIR, PROTO_GLOB))
             if '初版' not in os.path.basename(f) and '备份' not in os.path.basename(f)]
    if not files:
        return None
    files.sort(key=os.path.getmtime)
    return files[-1]


def main():
    proto = latest_proto()
    if not proto:
        print('找不到原型文件', file=sys.stderr)
        sys.exit(1)
    with open(proto, encoding='utf-8') as f:
        s = f.read()
    with open(JS_PATH, encoding='utf-8') as f:
        js = f.read()

    # ---------- 1. 注入侧栏固定块 ----------
    block = (
        MARK_BEGIN +
        '<div class="prd-box" id="prdBox">'
        '<div class="prd-box-hd">原型说明</div>'
        '<div class="prd-box-btns">'
        '<button class="prd-btn" onclick="PRDPack.view()">查看 PRD 文档</button>'
        '<button class="prd-btn" onclick="PRDPack.download()">下载 PRD 文档</button>'
        '</div>'
        '<div class="prd-box-meta" id="prdMeta">—</div>'
        '</div>' + MARK_END
    )
    pat = re.compile(re.escape(MARK_BEGIN) + r'.*?' + re.escape(MARK_END), re.S)
    if pat.search(s):
        s = pat.sub(lambda m: block, s, count=1)
    else:
        # 插在 <div class="menu" id="menu"></div> 之前（真实原型里为缩进的 div）
        anchor = '<div class="menu" id="menu"></div>'
        # 真实原型是缩进的：    <div class="menu" id="menu"></div>
        pat_anchor = re.compile(r'([ \t]*)<div class="menu" id="menu"></div>')
        m = pat_anchor.search(s)
        if m:
            indent = m.group(1)
            ins = ('\n' + indent + block + '\n' + indent +
                   '<div class="menu" id="menu"></div>')
            s = s[:m.start()] + ins + s[m.end():]
        else:
            print('未找到菜单容器，放弃注入侧栏块', file=sys.stderr)

    # ---------- 2. 注入样式 ----------
    css = (
        '<style id="prdUiCss">'
        '.prd-box{padding:8px 12px 10px;border-bottom:1px solid rgba(255,255,255,.08);display:none;}'
        '.app.on .prd-box,.side.on .prd-box,.prd-box.on{display:block;}'
        '.prd-box-hd{font-size:11px;color:#6E8BB5;letter-spacing:1px;margin-bottom:6px;}'
        '.prd-box-btns{display:flex;flex-direction:column;gap:5px;}'
        '.prd-btn{background:rgba(111,168,255,.14);border:1px solid rgba(111,168,255,.35);'
        'color:#C4D6F0;font-size:12px;padding:6px 8px;border-radius:6px;cursor:pointer;text-align:left;font-family:inherit;}'
        '.prd-btn:hover{background:rgba(111,168,255,.28);color:#fff;}'
        '.prd-box-meta{font-size:10.5px;color:#6E8BB5;margin-top:6px;line-height:1.5;}'
        '.prd-ver-line{font-size:10px;color:#5F7FA8;padding:4px 10px 6px;}'
        '</style>'
    )
    if 'id="prdUiCss"' in s:
        s = re.sub(r'<style id="prdUiCss">.*?</style>', css, s, count=1, flags=re.S)
    else:
        s = s.replace('</head>', css + '\n</head>', 1)

    # ---------- 3. 注入 JS（内联脚本，放在 </script> 前） ----------
    tail = (
        "(function(){function show(){var b=document.getElementById('prdBox');"
        "var a=document.getElementById('app');if(!b||!a)return;"
        "var d=PRDPack.load();if(!d)return;"
        "var m=document.getElementById('prdMeta');if(m)m.textContent=PRDPack.meta();"
        "if(a.style.display!=='none')b.classList.add('on');}"
        "if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',function(){setTimeout(show,0);});"
        "else setTimeout(show,0);"
        "var _t=window.doLogin;if(typeof _t==='function'&&!_t.__prd){window.doLogin=function(){var r=_t.apply(this,arguments);setTimeout(show,30);return r;};window.doLogin.__prd=true;}"
        "})();"
    )
    js_block = '<script id="prdPackJs">\n' + js + '\n' + tail + '\n</script>'
    if 'id="prdPackJs"' in s:
        s = re.sub(r'<script id="prdPackJs">.*?</script>', lambda m: js_block, s, count=1, flags=re.S)
    else:
        s = s.replace('</body>', js_block + '\n</body>', 1)

    with open(proto, 'w', encoding='utf-8') as f:
        f.write(s)
    print('注入完成：', os.path.basename(proto))


if __name__ == '__main__':
    main()
    print('下一步：python3 tools/build_prd_pack.py  生成 PRD 数据包')
