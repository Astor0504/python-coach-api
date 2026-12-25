// 靜態課文頁：選擇題即時對答案、複製程式碼、標記完成。不連網；進度只存在這個瀏覽器。
const EN = document.documentElement.lang === 'en';
document.addEventListener('click', e => {
  const b = e.target.closest('button');
  if (!b) return;
  if (b.dataset.copy !== undefined) {
    const text = b.closest('.code').querySelector('pre code').textContent;
    const done = t => { b.textContent = t; setTimeout(() => { b.textContent = EN ? 'Copy' : '複製'; }, 1500); };
    if (!navigator.clipboard) return done(EN ? 'Select it manually' : '請手動選取');
    navigator.clipboard.writeText(text).then(() => done(EN ? 'Copied' : '已複製'), () => done(EN ? 'Select it manually' : '請手動選取'));
    return;
  }
  const q = b.closest('.q[data-correct]');
  if (!q) return;
  const right = [...b.parentNode.children].indexOf(b) === Number(q.dataset.correct);
  q.querySelectorAll('.choices button').forEach(x => x.classList.remove('right', 'wrong'));
  b.classList.add(right ? 'right' : 'wrong');
  const fb = q.querySelector('.fb');
  fb.innerHTML = `<strong>${right ? (EN ? 'Correct.' : '答對了。') : (EN ? 'Not quite. Try again.' : '還不對，再試一次。')}</strong> `;
  fb.append(...q.querySelector(right ? 'template.why' : 'template.hint').content.cloneNode(true).childNodes);
});

// ── 進度 ── 跟首頁共用 localStorage 的 py_done（完成的章節編號陣列，0–18），格式不可改
(() => {
  const KEY = 'py_done', TOTAL = 19;
  const say = (zh, en) => EN ? en : zh;
  const read = () => {
    try { const a = JSON.parse(localStorage.getItem(KEY) || '[]'); return new Set(Array.isArray(a) ? a : []); }
    catch (e) { return new Set(); }
  };
  const save = done => {
    try { localStorage.setItem(KEY, JSON.stringify([...done])); return true; }
    catch (e) { return false; }
  };
  // 「第 3 章／Chapter 3」→ 2；「補充 A／Bonus A」→ 16。常見問題頁沒有章節編號，回傳 -1
  const chapterId = text => {
    const m = text.trim().match(/^(?:第 (\d+) 章|Chapter (\d+)|(?:補充|Bonus) ([ABC]))$/);
    return !m ? -1 : m[3] ? 16 + 'ABC'.indexOf(m[3]) : (m[1] || m[2]) - 1;
  };
  const count = done => say(`已完成 ${done.size} / ${TOTAL} 章`, `${done.size} of ${TOTAL} chapters done`);
  const tag = (el, text) => {
    el.querySelector('.tag')?.remove();
    if (text) el.insertAdjacentHTML('beforeend', `<span class="tag">${text}</span>`);
  };
  const DONE = say('✓ 已完成', '✓ Done');
  // 從別頁按上一頁回來、或在別的分頁標記時，重畫一次
  const keepFresh = draw => {
    draw();
    addEventListener('pageshow', e => { if (e.persisted) draw(); });
    addEventListener('storage', e => { if (e.key === KEY || e.key === null) draw(); });
  };

  // 課程目錄：總進度、「繼續」按鈕、每章的完成標示
  const rows = [...document.querySelectorAll('.index a')]
    .map(a => ({ a, n: a.querySelector('.n'), id: chapterId(a.querySelector('.n').textContent) }))
    .filter(row => row.id >= 0);
  if (rows.length) {
    const box = document.createElement('div');
    box.className = 'resume';
    box.innerHTML = '<p></p><div class="bar"></div><a class="go"></a>';
    document.querySelector('h1').nextElementSibling.after(box);
    const [text, bar, go] = box.children;
    keepFresh(() => {
      const done = read(), next = rows.find(row => !done.has(row.id));
      rows.forEach(row => {
        const now = row === next;
        row.a.classList.toggle('now', now);
        tag(row.n, done.has(row.id) ? DONE : now && done.size ? say('接著讀', 'Up next') : now ? say('從這裡開始', 'Start here') : '');
      });
      text.textContent = count(done);
      bar.style.setProperty('--done', `${done.size / TOTAL * 100}%`);
      go.hidden = !next;
      if (!next) return;
      const title = next.a.querySelector('strong').textContent;
      const name = next.n.firstChild.textContent;
      go.href = next.a.getAttribute('href');
      go.textContent = done.size ? say(`繼續：${name} ${title}\u00a0→`, `Continue: ${name}, ${title}\u00a0→`) : say('從第 1 章開始讀\u00a0→', 'Start with Chapter 1\u00a0→');
    });
    return;
  }

  // 課文頁：章末的「標記這章完成」
  const nav = document.querySelector('.next'), kicker = document.querySelector('.kicker');
  const id = nav && kicker ? chapterId(kicker.textContent) : -1;
  if (id < 0) return;
  const box = document.createElement('div');
  box.className = 'mark';
  box.innerHTML = '<button type="button"></button><span role="status"></span>';
  const [button, status] = box.children;
  nav.before(box);
  if (!nav.querySelector('[rel=next]')) {
    nav.insertAdjacentHTML('beforeend', `<a class="go" href="${EN ? '../' : ''}index.html">${say('回課程目錄看進度', 'Back to all chapters')}&nbsp;→</a>`);
  }
  const draw = () => {
    const done = read(), on = done.has(id);
    button.setAttribute('aria-pressed', on);
    button.title = on ? say('再按一次可取消完成', 'Press again to undo') : '';
    button.textContent = on ? say('✓ 這章已完成', '✓ Chapter done') : say('標記這章完成', 'Mark this chapter done');
    status.textContent = count(done);
    tag(kicker, on ? DONE : '');
  };
  button.onclick = () => {
    const done = read();
    if (!done.delete(id)) done.add(id);
    if (save(done)) draw();
    else status.textContent = say('這個瀏覽器不能儲存進度', 'This browser cannot save progress');
  };
  keepFresh(draw);
})();
