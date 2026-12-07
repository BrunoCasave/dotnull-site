// ストアのボタン：使っている端末のストアを先に並べ、スマホでは画面下に固定のボタンを出す
(function () {
  var ua = navigator.userAgent || '';
  var ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
  var android = /Android/.test(ua);
  var mine = ios ? 'ios' : android ? 'android' : null;
  if (mine) {
    var groups = document.querySelectorAll('.stores');
    for (var i = 0; i < groups.length; i++) {
      var b = groups[i].querySelector('[data-store="' + mine + '"]');
      if (b) groups[i].insertBefore(b, groups[i].firstChild);
    }
  }
  var bar = document.querySelector('.store-bar');
  if (!bar) return;
  if (mine) {
    var other = bar.querySelector('[data-store="' + (mine === 'ios' ? 'android' : 'ios') + '"]');
    if (other && bar.querySelector('[data-store="' + mine + '"]')) other.hidden = true;
  }
  bar.hidden = false;
  // ファーストビューと最後のダウンロード欄が見えている間は隠す（ボタンが二重にならないように）
  var watch = document.querySelectorAll('.hero .stores, .cta');
  if (!('IntersectionObserver' in window) || !watch.length) { bar.classList.add('show'); return; }
  var seen = {};
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { seen[e.target === watch[0] ? 0 : 1] = e.isIntersecting; });
    bar.classList.toggle('show', !seen[0] && !seen[1]);
  });
  for (var j = 0; j < watch.length; j++) io.observe(watch[j]);
})();
