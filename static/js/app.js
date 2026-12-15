(function () {
  'use strict';
  var root = document.documentElement;
  // tema claro/oscuro (solo preferencia visual)
  var tb = document.getElementById('themeBtn');
  if (tb) tb.addEventListener('click', function () {
    var n = root.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
    root.setAttribute('data-bs-theme', n); try { localStorage.setItem('theme', n); } catch (e) {}
  });
  // menú móvil
  var side = document.getElementById('sidebar'), bd = document.getElementById('backdrop'), mb = document.getElementById('menuBtn');
  function toggle(open) { side.classList.toggle('open', open); bd.classList.toggle('show', open); }
  if (mb) { mb.addEventListener('click', function () { toggle(true); }); bd.addEventListener('click', function () { toggle(false); }); }
  // contadores animados
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!reduce) document.querySelectorAll('[data-count]').forEach(function (el) {
    var end = parseInt(el.dataset.count, 10) || 0, t0 = null;
    function step(t) { if (!t0) t0 = t; var p = Math.min(1, (t - t0) / 700); el.textContent = Math.round(end * (1 - Math.pow(1 - p, 3))); if (p < 1) requestAnimationFrame(step); }
    el.textContent = '0'; requestAnimationFrame(step);
  });
  // buscador global
  var inp = document.getElementById('globalSearch'), box = document.getElementById('searchResults'), timer;
  if (inp) {
    inp.addEventListener('input', function () {
      clearTimeout(timer); var q = inp.value.trim();
      if (q.length < 2) { box.classList.add('d-none'); return; }
      timer = setTimeout(function () {
        fetch(inp.dataset.url + '?q=' + encodeURIComponent(q), { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(function (items) {
          box.innerHTML = '';
          if (!items.length) { box.innerHTML = '<div class="p-2 small text-muted">Sin resultados</div>'; }
          items.forEach(function (i) {
            var a = document.createElement('a'); a.href = i.url; a.className = 'sr-item';
            var s = document.createElement('strong'); s.textContent = i.label; var m = document.createElement('small'); m.textContent = i.type + ' · ' + i.sub;
            a.appendChild(s); a.appendChild(m); box.appendChild(a);
          });
          box.classList.remove('d-none');
        });
      }, 250);
    });
    document.addEventListener('click', function (e) { if (!box.contains(e.target) && e.target !== inp) box.classList.add('d-none'); });
  }
})();
