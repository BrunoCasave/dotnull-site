(()=>{
  const rows=document.querySelectorAll('.pick');
  const image=document.getElementById('shot');
  const text=document.querySelector('.detail');
  for(const row of rows)row.addEventListener('click',()=>{
    for(const r of rows)r.setAttribute('aria-pressed',String(row===r));
    image.src=row.dataset.img;
    image.alt=row.dataset.alt;
    text.textContent=row.dataset.detail;
  });
})();
