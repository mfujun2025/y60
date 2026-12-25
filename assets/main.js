/* 优乐林宽带优选网 交互脚本 */
(function () {
  'use strict';

  /* 移动端菜单 */
  var toggle = document.querySelector('.nav-toggle');
  var links = document.querySelector('.nav-links');
  if (toggle && links) {
    toggle.addEventListener('click', function () { links.classList.toggle('open'); });
    links.addEventListener('click', function (e) {
      if (e.target.tagName === 'A') links.classList.remove('open');
    });
  }

  /* 宽带筛选 + 分页加载 */
  var grid = document.getElementById('pkgGrid');
  if (grid) {
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.card'));
    var state = { isp: 'all', speed: 'all', type: 'all', region: 'all', q: '', sort: 'avg' };
    var PAGE = 24;
    var limit = PAGE;

    var resultLine = document.getElementById('resultLine');
    var empty = document.getElementById('emptyState');
    var searchInput = document.getElementById('pkgSearch');
    var regionSel = document.getElementById('fRegion');
    var sortSel = document.getElementById('fSort');
    var loadMore = document.getElementById('loadMore');

    function num(el, attr) {
      var v = parseFloat(el.getAttribute(attr));
      return isNaN(v) ? 0 : v;
    }

    function match(card) {
      var isp = card.getAttribute('data-isp');
      var region = card.getAttribute('data-region');
      var type = card.getAttribute('data-type');
      var speed = num(card, 'data-speed');
      var name = (card.getAttribute('data-name') || '') + (card.getAttribute('data-region') || '');

      if (state.isp !== 'all' && isp !== state.isp) return false;
      if (state.region !== 'all' && region !== state.region) return false;
      if (state.type !== 'all' && type !== state.type) return false;
      if (state.speed === 's300' && speed > 300) return false;
      if (state.speed === 's500' && speed !== 500) return false;
      if (state.speed === 's1000' && speed < 1000) return false;
      if (state.q && name.toLowerCase().indexOf(state.q.toLowerCase()) === -1) return false;
      return true;
    }

    function sorted(list) {
      var arr = list.slice();
      if (state.sort === 'avg') {
        arr.sort(function (a, b) { return num(a, 'data-avg') - num(b, 'data-avg'); });
      } else if (state.sort === 'total') {
        arr.sort(function (a, b) { return num(a, 'data-total') - num(b, 'data-total'); });
      } else if (state.sort === 'avgdesc') {
        arr.sort(function (a, b) { return num(b, 'data-avg') - num(a, 'data-avg'); });
      } else if (state.sort === 'speed') {
        arr.sort(function (a, b) { return num(b, 'data-speed') - num(a, 'data-speed') || num(a, 'data-avg') - num(b, 'data-avg'); });
      }
      return arr;
    }

    function render() {
      var hit = cards.filter(match);
      var ordered = sorted(hit);
      var shown = ordered.slice(0, limit);

      cards.forEach(function (c) { c.style.display = 'none'; });
      shown.forEach(function (c) { c.style.display = ''; });
      ordered.forEach(function (c) { grid.appendChild(c); });

      if (resultLine) {
        resultLine.innerHTML = '当前筛选结果：<b>' + hit.length + '</b> 款宽带可办，已显示 ' + shown.length + ' 款';
      }
      if (empty) empty.style.display = hit.length === 0 ? 'block' : 'none';
      if (loadMore) loadMore.hidden = shown.length >= hit.length;
    }

    Array.prototype.forEach.call(document.querySelectorAll('.chip[data-group]'), function (chip) {
      chip.addEventListener('click', function () {
        var group = chip.getAttribute('data-group');
        state[group] = chip.getAttribute('data-value');
        limit = PAGE;
        Array.prototype.forEach.call(
          document.querySelectorAll('.chip[data-group="' + group + '"]'),
          function (c) { c.classList.remove('active'); }
        );
        chip.classList.add('active');
        render();
      });
    });

    if (searchInput) {
      searchInput.addEventListener('input', function () {
        state.q = searchInput.value.trim();
        limit = PAGE;
        render();
      });
    }
    if (regionSel) {
      regionSel.addEventListener('change', function () {
        state.region = regionSel.value;
        limit = PAGE;
        render();
      });
    }
    if (sortSel) {
      sortSel.addEventListener('change', function () {
        state.sort = sortSel.value;
        render();
      });
    }
    if (loadMore) {
      loadMore.addEventListener('click', function () {
        limit += PAGE;
        render();
      });
    }

    render();
  }

  /* 回到顶部 */
  var toTop = document.querySelector('.to-top');
  if (toTop) {
    window.addEventListener('scroll', function () {
      if (window.scrollY > 600) toTop.classList.add('show');
      else toTop.classList.remove('show');
    }, { passive: true });
    toTop.addEventListener('click', function () {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }

  var y = document.getElementById('year');
  if (y) y.textContent = new Date().getFullYear();
})();
