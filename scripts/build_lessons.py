#!/usr/bin/env python3
"""把 scripts/lessons/ch*.json 變成靜態課文頁 lessons/*.html 和目錄 lessons/index.html。

用法：python3 scripts/build_lessons.py          產生
      python3 scripts/build_lessons.py --check  只檢查輸出是否為最新
改課文只改 JSON，再重跑本檔；接著跑 tools/site_pages.py 和 tools/seo_apply.py（工作站根目錄）。
那兩支工具加的區塊（seo、legal）會保留。
"""
import glob, html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'lessons')
KW = r'False|None|True|and|as|assert|break|class|continue|def|del|elif|else|except|finally|for|from|if|import|in|is|lambda|not|or|pass|raise|return|try|while|with|yield'
TOKEN = re.compile(r'''(?P<c>\#[^\n]*)|(?P<s>[rbfRBF]{0,2}(?:"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'))|(?P<k>\b(?:''' + KW + r''')\b)''')
esc = lambda s: html.escape(s, quote=True)

def hl(code, lang):
    if lang != 'python': return esc(code)
    out, i = [], 0
    for m in TOKEN.finditer(code):
        out.append(esc(code[i:m.start()])); out.append(f'<span class="{m.lastgroup}">{esc(m[0])}</span>'); i = m.end()
    return ''.join(out) + esc(code[i:])

def inline(s):
    parts = s.split('`')
    if len(parts) % 2 == 0: raise SystemExit(f'反引號沒有成對：{s[:60]}')
    return ''.join(f'<code>{esc(p)}</code>' if i % 2 else esc(p) for i, p in enumerate(parts))

def code(b):
    lang = b.get('lang', 'python')
    label = '終端機指令' if lang == 'bash' else 'Python' if b['run'] else 'Python（請在自己的電腦執行）'
    h = f'<div class="code"><header><span>{label}</span><button type="button" data-copy>複製</button></header><pre tabindex="0"><code>{hl(b["code"], lang)}</code></pre>'
    if b.get('stdin'): h += f'<div class="out"><b>執行時輸入</b><pre>{esc(b["stdin"].rstrip(chr(10)))}</pre></div>'
    if b['run']:
        if b.get('expect'): h += f'<div class="out"><b>執行結果</b><pre tabindex="0">{esc(b["expect"])}</pre></div>'
        if b.get('intentional_error'): h += f'<div class="out"><b>最後會出現錯誤</b><pre>{esc(b["intentional_error"])}</pre></div>'
    return h + '</div>'

def block(b):
    t = b['type']
    if t == 'p': return f'<p>{inline(b["text"])}</p>'
    if t == 'note': return f'<div class="box"><strong class="label">提醒</strong><p>{inline(b["text"])}</p></div>'
    if t == 'code': return code(b)
    if t == 'list': return '<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in b['items']) + '</ul>'
    if t == 'table': return '<div class="scroll" tabindex="0"><table><thead><tr>' + ''.join(f'<th scope="col">{inline(x)}</th>' for x in b['head']) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(x)}</td>' for x in r) + '</tr>' for r in b['rows']) + '</tbody></table></div>'
    raise SystemExit(f'不認得的區塊 {t}')

def question(i, p):
    h = f'<h3>{i}. {inline(p["q"])}</h3>'
    if p['kind'] == 'choice':
        h += '<div class="choices">' + ''.join(f'<button type="button">{inline(c)}</button>' for c in p['choices']) + '</div><p class="fb" role="status"></p>'
        h += f'<template class="hint">提示：{inline(p["hint"])}</template><template class="why">{inline(p["why"])}</template>'
        h += f'<noscript><details><summary>看答案</summary><p>{inline(p["choices"][p["correct"]])}。{inline(p["why"])}</p></details></noscript>'
        return f'<section class="q" data-correct="{p["correct"]}">{h}</section>'
    h += f'<details><summary>看提示</summary><p>{inline(p["hint"])}</p></details><details><summary>看參考答案</summary>{code(p)}<p>{inline(p["why"])}</p></details>'
    return f'<section class="q">{h}</section>'

FONTS = 'https://fonts.googleapis.com/css2?family=Archivo:wght@800;900&family=IBM+Plex+Mono:wght@400;500;600&family=Noto+Sans+TC:wght@400;500;600;700&display=swap'
ICON = re.search(r'<link rel="icon"[^\n]*', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())[0]

def page(title, desc, body):
    return f'''<!doctype html>
<html lang="zh-TW"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{ICON}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}" media="print" onload="this.media='all'">
<link rel="stylesheet" href="../lessons.css">
<script defer src="../lessons.js"></script>
<script defer src="/_vercel/insights/script.js"></script></head>
<body>
<header class="top"><a class="brand" href="../index.html">PY/TRACE</a><nav aria-label="網站"><a href="index.html">課程目錄</a><a href="../index.html">問 AI 教練</a></nav></header>
<main>
{body}
</main>
<footer>PY / TRACE Python 自動化學習實驗室</footer>
</body></html>
'''

def num(d): return f'第 {d["id"] + 1} 章' if d['id'] < 16 else f'補充 {"ABC"[d["id"] - 16]}'

def lesson(d, prev, nxt):
    b = [f'<p class="kicker">{num(d)}</p><h1>{esc(d["title"])}</h1>',
         f'<div class="goal"><strong>學完這章</strong><p>{inline(d["goal"])}</p></div>', f'<p>{inline(d["analogy"])}</p>',
         '<nav class="toc" aria-label="本章內容"><strong>本章內容</strong><ol>' + ''.join(f'<li><a href="#s{i}">{inline(s["h"])}</a></li>' for i, s in enumerate(d['sections'], 1)) + '<li><a href="#mistakes">常見錯誤</a></li><li><a href="#practice">練習</a></li></ol></nav>']
    for i, s in enumerate(d['sections'], 1): b.append(f'<h2 id="s{i}">{inline(s["h"])}</h2>' + '\n'.join(map(block, s['blocks'])))
    b.append('<h2 id="mistakes">常見錯誤</h2>' + ''.join(f'<h3>{inline(m["title"])}</h3><p>{inline(m["text"])}</p>' for m in d['mistakes']))
    b.append(f'<h2 id="practice">練習（{len(d["practice"])} 題）</h2>' + '\n'.join(question(i, p) for i, p in enumerate(d['practice'], 1)))
    b.append(f'<h2>用在工作上</h2><p>{inline(d["workplace"])}</p>')
    b.append('<h2>自我檢查</h2><ul>' + ''.join(f'<li>{inline(x)}</li>' for x in d['checklist']) + '</ul>')
    b.append('<h2>官方文件</h2><ul class="sources">' + ''.join(f'<li><a href="{esc(s["url"])}" rel="noopener" target="_blank">{esc(s["title"])}</a></li>' for s in d['sources']) + '</ul>')
    b.append('<nav class="next" aria-label="前後章">' + (f'<a href="{prev["slug"]}.html" rel="prev">← {num(prev)}　{esc(prev["title"])}</a>' if prev else '<span></span>') + (f'<a href="{nxt["slug"]}.html" rel="next">{num(nxt)}　{esc(nxt["title"])} →</a>' if nxt else '') + '</nav>')
    return page(d['seo_title'], d['description'], '\n'.join(b))

def toc(ds):
    li = lambda d: f'<li><a href="{d["slug"]}.html"><span class="n">{num(d)}</span><strong>{esc(d["title"])}</strong><span class="g">{inline(d["goal"])}</span></a></li>'
    b = '<h1>Python 課程目錄</h1><p>給沒寫過程式的上班族。每章約 15 到 20 分鐘，有可以照著執行的範例和練習題，答案就在頁面上。建議從第 1 章依序讀。</p>'
    b += '<h2>主課程</h2><ol class="index">' + ''.join(li(d) for d in ds if d['id'] < 16) + '</ol><h2>補充單元</h2><ol class="index">' + ''.join(li(d) for d in ds if d['id'] >= 16) + '</ol>'
    return page('Python 入門課程目錄：19 章從零開始學自動化', '免費的繁體中文 Python 入門課程，共 19 章。從變數、條件、迴圈、函式，到讀寫 CSV、測試、爬蟲和 Git，每章都有工作情境範例與附解答的練習。', b)

def main(check):
    ds = sorted((json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(ROOT, 'scripts/lessons/ch*.json'))), key=lambda d: d['id'])
    if [d['id'] for d in ds] != list(range(19)) or len({d['slug'] for d in ds}) != 19: raise SystemExit('章節編號或 slug 不完整')
    home = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    for d in ds:
        if f'title: "{d["title"]}"' not in home: raise SystemExit(f'標題跟 index.html 的 CHAPTERS 不同：{d["title"]}')
        if f'slug: "{d["slug"]}"' not in home: raise SystemExit(f'index.html 的 CHAPTERS 缺 slug：{d["slug"]}')
    files = {f'{d["slug"]}.html': lesson(d, ds[i - 1] if i else None, ds[i + 1] if i < 18 else None) for i, d in enumerate(ds)}
    files['index.html'] = toc(ds); os.makedirs(OUT, exist_ok=True); changed = 0
    for name, t in files.items():
        p = os.path.join(OUT, name); old = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        for pat, tail in ((r'\n?<!-- seo:start -->.*?<!-- seo:end -->', '</head>'), (r'<!-- legal:start -->.*?<!-- legal:end -->', '</footer>')):
            m = re.search(pat, old, re.S)
            if m: t = t.replace(tail, m[0] + tail, 1)
        if t != old:
            changed += 1
            if not check: open(p, 'w', encoding='utf-8').write(t)
    extra = set(os.listdir(OUT)) - set(files)
    print(f'{len(files)} 頁，{"待更新" if check else "已更新"} {changed} 頁' + (f'；多餘檔案 {sorted(extra)}' if extra else ''))
    return 1 if check and (changed or extra) else 0

if __name__ == '__main__': sys.exit(main('--check' in sys.argv))
