// 靜態課文頁：選擇題即時對答案、複製程式碼。不連網、不存資料。
document.addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.copy !== undefined) {
    const text = b.closest('.code').querySelector('pre code').textContent;
    const done = t => { b.textContent = t; setTimeout(() => { b.textContent = '複製'; }, 1500); };
    if (!navigator.clipboard) return done('請手動選取');
    navigator.clipboard.writeText(text).then(() => done('已複製'), () => done('請手動選取'));
    return;
  }
  const q = b.closest('.q[data-correct]');
  if (!q) return;
  const right = [...b.parentNode.children].indexOf(b) === Number(q.dataset.correct);
  q.querySelectorAll('.choices button').forEach(x => x.classList.remove('right', 'wrong'));
  b.classList.add(right ? 'right' : 'wrong');
  const fb = q.querySelector('.fb');
  fb.innerHTML = right ? '<strong>答對了。</strong>' : '<strong>還不對，再試一次。</strong>';
  fb.append(...q.querySelector(right ? 'template.why' : 'template.hint').content.cloneNode(true).childNodes);
});
