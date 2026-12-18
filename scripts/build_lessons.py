#!/usr/bin/env python3
"""把 scripts/lessons/ch*.json（中文）和 scripts/lessons-en/ch*.json（英文）變成靜態課文頁。
中文：lessons/*.html、lessons/index.html；英文：en/lessons/*.html、en/index.html。

用法：python3 scripts/build_lessons.py          產生
      python3 scripts/build_lessons.py --check  只檢查輸出是否為最新
改課文只改 JSON，再重跑本檔；接著跑 tools/site_pages.py 和 tools/seo_apply.py（工作站根目錄）。
那兩支工具加的區塊（seo、legal）會保留。
"""
import glob, html, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
SITE = re.search(r'<link rel="canonical" href="(https://[^"]+?)/?">', HOME)[1]   # 換網域只改 index.html 的 canonical
EN = False
t = lambda zh, en: en if EN else zh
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
    label = t('終端機指令', 'Terminal') if lang == 'bash' else 'Python' if b['run'] else t('Python（請在自己的電腦執行）', 'Python (run this on your computer)')
    h = f'<div class="code"><header><span>{label}</span><button type="button" data-copy>{t("複製", "Copy")}</button></header><pre tabindex="0"><code>{hl(b["code"], lang)}</code></pre>'
    if b.get('stdin'): h += f'<div class="out"><b>{t("執行時輸入", "What you type")}</b><pre>{esc(b["stdin"].rstrip(chr(10)))}</pre></div>'
    if b['run']:
        if b.get('expect'): h += f'<div class="out"><b>{t("執行結果", "Output")}</b><pre tabindex="0">{esc(b["expect"])}</pre></div>'
        if b.get('intentional_error'): h += f'<div class="out"><b>{t("最後會出現錯誤", "Ends with this error")}</b><pre>{esc(b["intentional_error"])}</pre></div>'
    return h + '</div>'

def block(b):
    k = b['type']
    if k == 'p': return f'<p>{inline(b["text"])}</p>'
    if k == 'note': return f'<div class="box"><strong class="label">{t("提醒", "Note")}</strong><p>{inline(b["text"])}</p></div>'
    if k == 'code': return code(b)
    if k == 'list': return '<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in b['items']) + '</ul>'
    if k == 'table': return '<div class="scroll" tabindex="0"><table><thead><tr>' + ''.join(f'<th scope="col">{inline(x)}</th>' for x in b['head']) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(x)}</td>' for x in r) + '</tr>' for r in b['rows']) + '</tbody></table></div>'
    raise SystemExit(f'不認得的區塊 {k}')

def question(i, p):
    h = f'<h3>{i}. {inline(p["q"])}</h3>'
    if p['kind'] == 'choice':
        h += '<div class="choices">' + ''.join(f'<button type="button">{inline(c)}</button>' for c in p['choices']) + '</div><p class="fb" role="status"></p>'
        h += f'<template class="hint">{t("提示：", "Hint: ")}{inline(p["hint"])}</template><template class="why">{inline(p["why"])}</template>'
        h += f'<noscript><details><summary>{t("看答案", "Show the answer")}</summary><p>{inline(p["choices"][p["correct"]])}{t("。", ". ")}{inline(p["why"])}</p></details></noscript>'
        return f'<section class="q" data-correct="{p["correct"]}">{h}</section>'
    h += f'<details><summary>{t("看提示", "Show a hint")}</summary><p>{inline(p["hint"])}</p></details><details><summary>{t("看參考答案", "Show one solution")}</summary>{code(p)}<p>{inline(p["why"])}</p></details>'
    return f'<section class="q">{h}</section>'

FONTS = 'https://fonts.googleapis.com/css2?family=Archivo:wght@800;900&family=IBM+Plex+Mono:wght@400;500;600&family=Noto+Sans+TC:wght@400;500;600;700&display=swap'
ICON = re.search(r'<link rel="icon"[^\n]*', open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read())[0]

def page(title, desc, body, path, pair, ld_obj=None, og_type='article'):
    """path、pair：這一頁和另一語言版本的網站路徑（例 lessons/x.html、en/lessons/x.html）"""
    up = '../' * path.count('/'); u = lambda x: f'{SITE}/' + re.sub(r'^en/index\.html$', 'en/', re.sub(r'^lessons/index\.html$', 'lessons/', x))
    seo = ''
    if EN:  # 中文頁的 SEO 標籤由 tools/seo_apply.py 加，英文頁在這裡一次寫好
        ld = json.dumps(ld_obj or {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': title, 'description': desc, 'url': u(path), 'inLanguage': 'en', 'isAccessibleForFree': True}, ensure_ascii=False).replace('<', '\\u003c')
        seo = f'''
<link rel="canonical" href="{u(path)}">
<link rel="alternate" hreflang="en" href="{u(path)}">
<link rel="alternate" hreflang="zh-Hant" href="{u(pair)}">
<link rel="alternate" hreflang="x-default" href="{u(path)}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{u(path)}">
<meta property="og:locale" content="en_US">
<meta name="twitter:card" content="summary">
<script type="application/ld+json">{ld}</script>'''
    toc_href = f'{up}en/index.html' if EN else f'{up}lessons/index.html'
    nav = f'<a href="{toc_href}">{t("課程目錄", "All chapters")}</a>' + t(f'<a href="{up}guides/index.html">常見問題</a><a href="{up}index.html">問 AI 教練</a>', '') + f'<a href="{up}{pair}" hreflang="{t("en", "zh-Hant")}" lang="{t("en", "zh-Hant")}">{t("English", "中文")}</a>'
    return f'''<!doctype html>
<html lang="{t("zh-TW", "en")}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">{seo}
{ICON}
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="{FONTS}" media="print" onload="this.media='all'">
<link rel="stylesheet" href="{up}lessons.css">
<script defer src="{up}lessons.js"></script>
<script defer src="/_vercel/insights/script.js"></script></head>
<body>
<header class="top"><a class="brand" href="{t(up + "index.html", toc_href)}">PY/TRACE</a><nav aria-label="{t("網站", "Site")}">{nav}</nav></header>
<main>
{body}
</main>
<footer>{t("PY / TRACE Python 自動化學習實驗室", f'PY / TRACE Python lessons · <a href="{up}en/about.html">About</a> · <a href="{up}en/privacy.html">Privacy</a>')}</footer>
</body></html>
'''

def num(d): return (t(f'第 {d["id"] + 1} 章', f'Chapter {d["id"] + 1}') if d['id'] < 16 else t('補充 ', 'Bonus ') + 'ABC'[d['id'] - 16])

RELATED_GUIDES = {
    3: [('python-print-vs-return.html', '想把計算結果交給程式接著用？'), ('python-if-comparison-boundary.html', '輸入人數後，怎麼檢查剛好達標')],
    4: [('python-if-comparison-boundary.html', '剛好達標為何沒進 if 條件'), ('python-dict-keyerror.html', '別把庫存 0 判成查無品項')],
    5: [('python-list-copy-deepcopy.html', '淺複製能不能分開內層清單'), ('python-dict-keyerror.html', '字典取值遇到 KeyError 先查什麼')],
    6: [('python-list-copy-deepcopy.html', '兩個變數為什麼會一起變')],
    7: [('python-if-comparison-boundary.html', '把門檻三筆輸入放進迴圈一起檢查')],
    9: [('python-print-vs-return.html', '為什麼印出 3 但變數收到 None'), ('python-list-copy-deepcopy.html', '傳入清單前，先決定是否保留原件')],
    14: [('python-dict-keyerror.html', '字典缺鍵和數量 0 怎麼分別驗證')],
}

def lesson(d, prev, nxt):
    h2 = lambda i, x: f'<h2{i}>{x}</h2>'
    b = [f'<p class="kicker">{num(d)}</p><h1>{esc(d["title"])}</h1>',
         f'<div class="goal"><strong>{t("學完這章", "By the end")}</strong><p>{inline(d["goal"])}</p></div>', f'<p>{inline(d["analogy"])}</p>',
         f'<nav class="toc" aria-label="{t("本章內容", "In this chapter")}"><strong>{t("本章內容", "In this chapter")}</strong><ol>' + ''.join(f'<li><a href="#s{i}">{inline(s["h"])}</a></li>' for i, s in enumerate(d['sections'], 1)) + f'<li><a href="#mistakes">{t("常見錯誤", "Common mistakes")}</a></li><li><a href="#practice">{t("練習", "Practice")}</a></li></ol></nav>']
    for i, s in enumerate(d['sections'], 1): b.append(h2(f' id="s{i}"', inline(s['h'])) + '\n'.join(map(block, s['blocks'])))
    b.append(h2(' id="mistakes"', t('常見錯誤', 'Common mistakes')) + ''.join(f'<h3>{inline(m["title"])}</h3><p>{inline(m["text"])}</p>' for m in d['mistakes']))
    b.append(h2(' id="practice"', t(f'練習（{len(d["practice"])} 題）', f'Practice ({len(d["practice"])} questions)')) + '\n'.join(question(i, p) for i, p in enumerate(d['practice'], 1)))
    b.append(h2('', t('用在工作上', 'Use it at work')) + f'<p>{inline(d["workplace"])}</p>')
    b.append(h2('', t('自我檢查', 'Check yourself')) + '<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in d['checklist']) + '</ul>')
    if not EN and d['id'] in RELATED_GUIDES:
        b.append(h2('', '延伸閱讀：常見問題排錯') + '<ul>' + ''.join(f'<li><a href="../guides/{slug}">{esc(label)}</a></li>' for slug, label in RELATED_GUIDES[d['id']]) + '</ul>')
    b.append(h2('', t('官方文件', 'Official documentation')) + '<ul class="sources">' + ''.join(f'<li><a href="{esc(s["url"])}" rel="noopener" target="_blank">{esc(s["title"])}</a></li>' for s in d['sources']) + '</ul>')
    sp = t('　', ': ')
    b.append(f'<nav class="next" aria-label="{t("前後章", "Previous and next")}">' + (f'<a href="{prev["slug"]}.html" rel="prev">← {num(prev)}{sp}{esc(prev["title"])}</a>' if prev else '<span></span>') + (f'<a href="{nxt["slug"]}.html" rel="next">{num(nxt)}{sp}{esc(nxt["title"])} →</a>' if nxt else '') + '</nav>')
    x = f'lessons/{d["slug"]}.html'
    en_url = f'{SITE}/en/{x}'
    en_root = f'{SITE}/en/'
    en_ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'WebSite', '@id': f'{en_root}#website', 'name': 'PY / TRACE', 'url': en_root, 'inLanguage': 'en'},
            {'@type': 'WebPage', '@id': f'{en_url}#webpage', 'url': en_url, 'name': d['seo_title'], 'description': d['description'], 'inLanguage': 'en', 'isPartOf': {'@id': f'{en_root}#website'}, 'breadcrumb': {'@id': f'{en_url}#breadcrumb'}, 'mainEntity': {'@id': f'{en_url}#article'}},
            {'@type': ['Article', 'LearningResource'], '@id': f'{en_url}#article', 'headline': d['title'], 'name': d['seo_title'], 'description': d['description'], 'url': en_url, 'inLanguage': 'en', 'isAccessibleForFree': True, 'learningResourceType': 'Lesson', 'teaches': d['checklist'], 'isPartOf': {'@id': f'{en_root}#website'}, 'mainEntityOfPage': {'@id': f'{en_url}#webpage'}},
            {'@type': 'BreadcrumbList', '@id': f'{en_url}#breadcrumb', 'itemListElement': [{'@type': 'ListItem', 'position': 1, 'name': 'All chapters', 'item': en_root}, {'@type': 'ListItem', 'position': 2, 'name': d['title']}]},
        ],
    } if EN else None
    return page(d['seo_title'], d['description'], '\n'.join(b), t(x, 'en/' + x), t('en/' + x, x), ld_obj=en_ld, og_type='article')

def toc(ds):
    li = lambda d: f'<li><a href="{t("", "lessons/")}{d["slug"]}.html"><span class="n">{num(d)}</span><strong>{esc(d["title"])}</strong><span class="g">{inline(d["goal"])}</span></a></li>'
    b = t('<h1>Python 課程目錄</h1><p>給沒寫過程式的上班族。每章約 15 到 20 分鐘，有可以照著執行的範例和練習題，答案就在頁面上。建議從第 1 章依序讀。</p>',
          '<h1>Learn Python for everyday work</h1><p>Free lessons for people who have never written code. Each chapter takes about 15 to 20 minutes and has examples you can run and practice with answers on the page. Start with Chapter 1 and read in order.</p>')
    b += f'<h2>{t("主課程", "Main course")}</h2><ol class="index">' + ''.join(li(d) for d in ds if d['id'] < 16) + f'</ol><h2>{t("補充單元", "Bonus chapters")}</h2><ol class="index">' + ''.join(li(d) for d in ds if d['id'] >= 16) + '</ol>'
    en_root = f'{SITE}/en/'
    en_title = 'Free Python course for beginners: automate office work'
    en_desc = 'A free Python course in 19 short chapters for people who have never coded. Learn variables, loops, functions, CSV files, tests and Git with office examples.'
    en_ld = {
        '@context': 'https://schema.org',
        '@graph': [
            {'@type': 'WebSite', '@id': f'{en_root}#website', 'name': 'PY / TRACE', 'url': en_root, 'inLanguage': 'en'},
            {'@type': 'CollectionPage', '@id': f'{en_root}#webpage', 'url': en_root, 'name': en_title, 'description': en_desc, 'inLanguage': 'en', 'isPartOf': {'@id': f'{en_root}#website'}, 'mainEntity': {'@id': f'{en_root}#itemlist'}},
            {'@type': 'ItemList', '@id': f'{en_root}#itemlist', 'name': en_title, 'itemListElement': [{'@type': 'ListItem', 'position': idx, 'name': d['title'], 'url': f'{en_root}lessons/{d["slug"]}.html'} for idx, d in enumerate(ds, 1)]},
        ],
    } if EN else None
    return page(t('Python 入門課程目錄：19 章從零開始學自動化', en_title),
                t('免費的繁體中文 Python 入門課程，共 19 章。從變數、條件、迴圈、函式，到讀寫 CSV、測試、爬蟲和 Git，每章都有工作情境範例與附解答的練習。', en_desc),
                b, t('lessons/index.html', 'en/index.html'), t('en/index.html', 'lessons/index.html'), ld_obj=en_ld, og_type='website')

def load(folder):
    ds = sorted((json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(ROOT, 'scripts', folder, 'ch*.json'))), key=lambda d: d['id'])
    if [d['id'] for d in ds] != list(range(19)) or len({d['slug'] for d in ds}) != 19: raise SystemExit(f'{folder}：章節編號或 slug 不完整')
    return ds

def main(check):
    global EN
    zh, en = load('lessons'), load('lessons-en')
    for d, e in zip(zh, en):
        if f'title: "{d["title"]}"' not in HOME: raise SystemExit(f'標題跟 index.html 的 CHAPTERS 不同：{d["title"]}')
        if f'slug: "{d["slug"]}"' not in HOME: raise SystemExit(f'index.html 的 CHAPTERS 缺 slug：{d["slug"]}')
        if d['slug'] != e['slug']: raise SystemExit(f'中英文 slug 不同：{d["slug"]}')
    files = {}
    for EN, ds, pre in ((False, zh, ''), (True, en, 'en/')):
        files.update({f'{pre}lessons/{d["slug"]}.html': lesson(d, ds[i - 1] if i else None, ds[i + 1] if i < 18 else None) for i, d in enumerate(ds)})
        files['en/index.html' if EN else 'lessons/index.html'] = toc(ds)
    changed = 0
    for name, x in files.items():
        p = os.path.join(ROOT, name); os.makedirs(os.path.dirname(p), exist_ok=True); old = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
        for pat, tail in ((r'\n?<!-- seo:start -->.*?<!-- seo:end -->', '</head>'), (r'<!-- legal:start -->.*?<!-- legal:end -->', '</footer>')):
            m = re.search(pat, old, re.S)
            if m: x = x.replace(tail, m[0] + tail, 1)
        if x != old:
            changed += 1
            if not check: open(p, 'w', encoding='utf-8').write(x)
    extra = {f'{d}/{f}' for d in ('lessons', 'en/lessons') for f in os.listdir(os.path.join(ROOT, d))} - set(files)
    print(f'{len(files)} 頁，{"待更新" if check else "已更新"} {changed} 頁' + (f'；多餘檔案 {sorted(extra)}' if extra else ''))
    return 1 if check and (changed or extra) else 0

if __name__ == '__main__': sys.exit(main('--check' in sys.argv))
