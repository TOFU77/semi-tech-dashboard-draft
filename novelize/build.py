"""Render the manuscripts into static GitHub Pages. Run: python novelize/build.py."""
import csv
import html
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'novelize/manuscripts'
DEST = ROOT / 'docs/novelize'
BASE = 'https://tofu77.github.io/semi-tech-dashboard-draft/'
CASES = sorted(csv.DictReader((ROOT / 'data/initial/cases.csv').open(encoding='utf-8-sig')),
               key=lambda item: (item['decade'], item['case_id']))
LINK = re.compile(r'\[([^\]]+)\]\((https://[^\s)]+)\)')

def inline(text):
    out, previous = [], 0
    for match in LINK.finditer(text):
        out += [html.escape(text[previous:match.start()]),
                f'<a href="{html.escape(match[2], quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(match[1])}</a>']
        previous = match.end()
    out.append(html.escape(text[previous:]))
    return ''.join(out)

def read_manuscript(path):
    content = path.read_text(encoding='utf-8').strip()
    body, sep, sources = content.partition('\n## 資料\n')
    title, *paragraphs = body.split('\n\n')
    assert title.startswith('# ') and paragraphs, path
    return title[2:], paragraphs, [item[2:] for item in sources.splitlines() if item.startswith('- ')]

def document(title, css, body, canonical=''):
    return f'''<!doctype html>
<html lang="ja">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>{html.escape(title)} — 半導体産業の通史</title>
  <link rel="stylesheet" href="{css}">
{canonical}
</head>
<body>
{body}
</body>
</html>
'''

def head(url, description):
    return f'  <link rel="canonical" href="{html.escape(url)}">\n  <meta name="description" content="{html.escape(description)}">'

def header(contents):
    return f'''<header class="masthead">
  <a class="series" href="{contents}">半導体産業の通史</a>
  <a class="back" href="{BASE}">本編に戻る</a>
</header>'''

def page_link(case, text):
    if case and (SOURCE / f"{case['case_id']}.md").exists():
        return f'<a class="page-link" href="../{case["case_id"]}/">{text}</a>'
    return f'<button class="page-link" disabled>{text}</button>'

def main():
    DEST.mkdir(parents=True, exist_ok=True)
    written = {p.stem:read_manuscript(p) for p in SOURCE.glob('C*.md')}
    assert not set(written) - {c['case_id'] for c in CASES}
    entries = []
    for i, case in enumerate(CASES):
        cid = case['case_id']
        decade = case['decade'].replace('s', '年代')
        if cid not in written:
            entries.append(f'<li class="unwritten"><span>{i+1:02d}　{html.escape(case["event"])}</span><small>{decade} · {cid} · 未執筆</small></li>')
            continue
        title, paragraphs, sources = written[cid]
        entries.append(f'<li><a href="{cid}/">{i+1:02d}　{html.escape(title)}</a><small>{decade} · {cid}</small></li>')
        prev = CASES[i-1] if i else None
        nxt = CASES[i+1] if i+1<len(CASES) else None
        article = '\n'.join(f'    <p>{inline(p.strip())}</p>' for p in paragraphs)
        source_list = '\n'.join(f'      <li>{inline(s)}</li>' for s in sources)
        path = DEST / cid / 'index.html'
        path.parent.mkdir(exist_ok=True)
        body = f'''{header("../contents.html")}
<main>
  <header>
    <div class="chapter">第{i+1}頁　{decade}</div>
    <h1>{html.escape(title)}</h1>
  </header>
  <hr>
  <article>
{article}
  </article>
  <div class="ending" aria-hidden="true">・　・　・</div>
  <nav class="pages" aria-label="ページ移動">
    {page_link(prev, "‹ 前の頁")}
    <a class="page-count" href="../contents.html">{i+1} / {len(CASES)}</a>
    {page_link(nxt, "次の頁 ›")}
  </nav>
  <details>
    <summary>この頁の資料</summary>
    <p>本編 {cid}（{html.escape(case['event'])}、{html.escape(case['source'])}）をもとに再構成した読み物。筆者が実際に見聞きしたという記録ではない。本文中のリンクから関連するWikipedia項目を開ける。</p>
    <ul>
{source_list}
    </ul>
  </details>
  <p class="reader-data"><a href="../../data/">研究・分析用データ</a></p>
</main>'''
        path.write_text(document(title,'../style.css',body,head(f'{BASE}novelize/{cid}/', f"{decade}。{case['event']}（{case['theme']}）。{case['driving_application']}に向けた技術の転換点をたどる読み物")),encoding='utf-8')
    contents = f'''{header("contents.html")}
<main>
  <h1>目次</h1>
  <p class="chapter">執筆済み {len(written)} / {len(CASES)} 頁</p>
  <ol class="contents">{''.join(entries)}</ol>
  <p class="reader-data"><a href="../data/">研究・分析用データ</a></p>
</main>'''
    (DEST/'contents.html').write_text(document('目次','style.css',contents,head(f'{BASE}novelize/contents.html', f'半導体技術の転換点{len(written)}件を年代順にたどる読み物の目次')),encoding='utf-8')
    (DEST/'index.html').write_text('''<!doctype html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="refresh" content="0; url=C01/"><title>半導体産業の通史</title></head>
<body><a href="C01/">第一頁を読む</a>　<a href="contents.html">目次</a></body></html>
''',encoding='utf-8')
    print(f'執筆済み {len(written)}/{len(CASES)} 頁 ({len(written)/len(CASES):.1%})')

if __name__ == '__main__':
    main()
