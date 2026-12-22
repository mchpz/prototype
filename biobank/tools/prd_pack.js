/* prd_pack.js —— 原型内「原型说明」栏 + PRD 查看/下载（智慧生物样本资源研究平台 / biobank）
 * 依赖原型 HTML 内嵌的 prdPack 数据块（application/json，tools/build_prd_pack.py 生成）
 * 入口：PRDPack.init() 挂到横向二级导航 #sidebar 右端；PRDPack.view() 新窗口查看；PRDPack.download() 下载 md
 * 注：本原型的 renderSidebar() 每次切模块都会重写 #sidebar 的 innerHTML，所以每次渲染后都要重新挂载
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

  function notify(msg) {
    if (typeof window.toast === 'function') { try { window.toast(msg); return; } catch (e) {} }
    window.alert(msg);
  }

  /* 新窗口打开完整版 PRD（HTML 渲染版） */
  function view() {
    var d = load();
    if (!d || !d.viewHtml) { notify('未找到 PRD 数据，请先运行 tools/build_prd_pack.py'); return; }
    var blob = new Blob([d.viewHtml], { type: 'text/html;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    window.open(url, '_blank');
    setTimeout(function () { URL.revokeObjectURL(url); }, 60000);
  }

  /* 下载 PRD 的 md 文件 */
  function download() {
    var d = load();
    if (!d || !d.mdBase64) { notify('未找到 PRD 数据，请先运行 tools/build_prd_pack.py'); return; }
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
      notify('PRD 下载失败：' + (e && e.message || e));
    }
  }

  /* 版本文字：PRD 文件版本（取内嵌数据包） */
  function metaText() {
    var d = load();
    if (!d) return '';
    return (d.version || '—') + ' · 更新于 ' + (d.date || '—');
  }

  function protoVer() { return window.PRD_PROTO_VERSION || '—'; }

  /* 侧栏块（横向二级导航右端）：每次 renderSidebar 重写 #sidebar 后重新挂载 */
  function boxHtml(d) {
    var v = 'PRD ' + ((d && d.version) || '—');
    return '<div class="prd-box" id="prdBox">' +
      '<span class="prd-box-hd">原型说明</span>' +
      '<span class="prd-badge" id="prdProtoVer" title="原型版本">原型 ' + protoVer() + '</span>' +
      '<span class="prd-badge prd-badge-prd" id="prdMeta" title="PRD 文件版本" title2="' + metaText() + '">' + v + '</span>' +
      '<button class="prd-btn" type="button" onclick="PRDPack.view()">查看 PRD 文档</button>' +
      '<button class="prd-btn" type="button" onclick="PRDPack.download()">下载 PRD 文档</button>' +
      '</div>';
  }

  function init() {
    var d = load();
    var sb = el('sidebar');
    if (!sb) return;
    if (!el('prdBox')) sb.insertAdjacentHTML('beforeend', boxHtml(d));
    var meta = el('prdMeta'); if (meta) meta.textContent = 'PRD ' + ((d && d.version) || '—');
    var pv = el('prdProtoVer'); if (pv) pv.textContent = '原型 ' + protoVer();
  }

  return { init: init, view: view, download: download, meta: metaText, load: load, protoVer: protoVer };
})();

/* 二级导航重建后保持入口（biobank 原型：renderSidebar 每次会重写 #sidebar） */
(function () {
  function hook() {
    if (typeof window.renderSidebar === 'function' && !window.renderSidebar.__prdHooked) {
      var orig = window.renderSidebar;
      window.renderSidebar = function () { orig.apply(this, arguments); try { PRDPack.init(); } catch (e) {} };
      window.renderSidebar.__prdHooked = true;
    }
    PRDPack.init();
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', hook);
  else hook();
})();
