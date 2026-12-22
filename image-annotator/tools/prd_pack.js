/* prd_pack.js —— 原型内「原型说明」面板 + PRD 查看/下载
 * 依赖原型 HTML 内嵌的 id=prdPack 的 application/json 数据块（由 tools/build_prd_pack.py 生成）
 * 接口：PRDPack.init() 挂载到侧栏；PRDPack.view() 新窗口查看；PRDPack.download() 下载 md
 */
var PRDPack = (function () {
  var data = null;

  function el(id) { return document.getElementById(id); }

  function load() {
    if (data) return data;
    var node = el('prdPack');
    if (!node) return null;
    try { data = JSON.parse(node.textContent); } catch (e) { data = null; }
    return data;
  }

  /* 新窗口打开完整版 PRD（HTML 渲染版） */
  function view() {
    var d = load();
    if (!d || !d.viewHtml) { toast('未找到 PRD 数据，请先运行 tools/build_prd_pack.py'); return; }
    var blob = new Blob([d.viewHtml], { type: 'text/html;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    window.open(url, '_blank');
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  }

  /* 下载 PRD 的 md 文件 */
  function download() {
    var d = load();
    if (!d || !d.mdBase64) { toast('未找到 PRD 数据，请先运行 tools/build_prd_pack.py'); return; }
    try {
      var bin = atob(d.mdBase64);
      var bytes = new Uint8Array(bin.length);
      for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      var blob = new Blob([bytes], { type: 'text/markdown;charset=utf-8' });
      var url = URL.createObjectURL(blob);
      var a = document.createElement('a');
      a.href = url;
      a.download = d.fileName || 'PRD.md';
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(function () { URL.revokeObjectURL(url); }, 10000);
    } catch (e) {
      toast('PRD 下载失败：' + (e && e.message || e));
    }
  }

  /* 版本信息（侧栏脚注 / 顶部 chip 用） */
  function metaText() {
    var d = load();
    if (!d) return '';
    var v = d.version || 'V0.1';
    return v + ' · 更新于 ' + (d.date || '—');
  }

  /* 把入口渲染进侧栏（在 renderMenu 末尾调用） */
  function mount() {
    var d = load();
    var metaEl = el('prdMeta');
    if (metaEl) metaEl.textContent = metaText() || '—';
    var foot = el('sideFoot');
    if (foot && d) {
      var fm = metaText();
      if (fm && foot.innerHTML.indexOf('PRD ' + fm) === -1) {
        foot.innerHTML = foot.innerHTML + '<br><span class="prd-meta" title="PRD 版本">PRD ' + fm + '</span>';
      }
    }
  }

  /* 往 #menu 追加「原型说明」组（若原型已有菜单容器） */
  function injectMenu() {
    var menu = el('menu');
    if (!menu || el('prdMenuGroup')) return;
    var d = load();
    if (!d) return;
    var h = '';
    h += '<div class="grp" id="prdMenuGroup">原型说明</div>';
    h += '<div class="mi prd-mi" onclick="PRDPack.view()"><span>▤</span><span>查看 PRD 文档</span></div>';
    h += '<div class="mi prd-mi" onclick="PRDPack.download()"><span>⇩</span><span>下载 PRD 文档</span></div>';
    h += '<div class="prd-ver-line">' + metaText() + '</div>';
    menu.insertAdjacentHTML('beforeend', h);
  }

  function init() {
    injectMenu();
    mount();
  }

  return { init: init, view: view, download: download, meta: metaText, load: load };
})();

/* 菜单重建后保持入口（若原型有 renderMenu 会被重写） */
(function () {
  function hook() {
    if (typeof window.renderMenu === 'function' && !renderMenu.__prdHooked) {
      var orig = renderMenu;
      window.renderMenu = function () { orig.apply(this, arguments); try { PRDPack.init(); } catch (e) {} };
      window.renderMenu.__prdHooked = true;
    }
    PRDPack.init();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hook);
  else hook();
})();
