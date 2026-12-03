// 紹介ページの調色画面イメージ：塗料を足すたびに ΔE が下がり、合格するまでを繰り返す
(function () {
  var demo = document.querySelector('.demo');
  if (!demo) return;
  var des = demo.querySelectorAll('[data-de] span');
  var log = demo.querySelector('.demo-log');
  var moves = (demo.getAttribute('data-moves') || '').split('|');
  var adds = (demo.getAttribute('data-adds') || '').split('|');
  // 正面・すかし・日陰の ΔE2000（style.css の色から計算した値。step 0 → 3）
  var values = [
    [2.82, 4.39, 3.40],
    [1.73, 2.26, 1.83],
    [1.03, 1.30, 1.26],
    [0.18, 0.75, 0.36]
  ];
  var lang = document.documentElement.lang || 'ja';
  var comma = /^(es|fr|pt|de)/.test(lang);
  function fmt(n) { var s = n.toFixed(2); return comma ? s.replace('.', ',') : s; }
  function show(step) {
    demo.setAttribute('data-step', String(step));
    for (var i = 0; i < des.length; i++) {
      var v = values[step][i];
      des[i].textContent = fmt(v);
      var b = des[i].parentNode;
      b.className = 'de' + (v <= 1 ? ' ok' : v <= 2 ? ' mid' : '');
    }
    if (log) log.textContent = step === 0 ? ' ' : (moves[step - 1] || '') + '  ' + (adds[step - 1] || '');
  }
  show(0);
  if (window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches) { show(3); return; }
  var step = 0;
  function tick() {
    if (step === 3) { step = 0; show(0); setTimeout(tick, 1800); return; }
    demo.classList.add('press');
    setTimeout(function () { demo.classList.remove('press'); step += 1; show(step); setTimeout(tick, step === 3 ? 3200 : 1900); }, 260);
  }
  setTimeout(tick, 1400);
})();
