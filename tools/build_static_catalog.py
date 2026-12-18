#!/usr/bin/env python3
"""Build docs/ from original Markdown; requires pandoc, PyYAML and lxml."""
import datetime as dt
import html, json, pathlib, re, shutil, subprocess, sys
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import yaml
from lxml import html as LH, etree

root=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else '.').resolve()
out=pathlib.Path(sys.argv[2] if len(sys.argv)>2 else root/'docs').resolve()
out.mkdir(parents=True,exist_ok=True)
base='https://catalog.docnow.io'
email=re.compile(r'[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}')
def esc(x): return html.escape(str(x),quote=True)
def day(x): return str(x)[:10]
def timestamp(x):
    return x.isoformat().replace('+00:00','Z') if isinstance(x,dt.datetime) else str(x)
def fmt(x):
    try: return dt.date.fromisoformat(day(x)).strftime('%m/%d/%Y')
    except ValueError: return str(x)
def safeurl(u):
    return isinstance(u,str) and urlsplit(u).scheme.lower() in ('http','https') and bool(urlsplit(u).netloc)
def desc(md):
    raw=subprocess.check_output(['pandoc','--from=gfm-autolink_bare_uris','--to=html5','--wrap=none'],input=md.encode()).decode()
    node=LH.fragment_fromstring(raw,create_parent='div')
    allowed=set('p a li em td code ul ol tr th h1 h2 h3 h4 img table thead tbody strong blockquote pre br hr del s'.split())
    for el in list(node.iterdescendants()):
        if not isinstance(el.tag,str):
            el.drop_tree(); continue
        if el.tag not in allowed:
            el.drop_tag(); continue
        attrs=dict(el.attrib); el.attrib.clear()
        if el.tag=='a':
            u=attrs.get('href','')
            if safeurl(u) and not email.search(u): el.set('href',u)
            elif u.startswith('mailto:'): el.text='[contact email omitted]'; el.drop_tag()
            else: el.drop_tag()
        elif el.tag=='img':
            u=attrs.get('src','')
            if u.startswith('/images/') and (root/'static'/u.lstrip('/')).is_file():
                el.set('src','../..'+u); el.set('alt',attrs.get('alt',''));
                if 'title' in attrs: el.set('title',attrs['title'])
            elif safeurl(u):
                el.tag='a'; el.set('href',u); el.text='View image: '+attrs.get('alt','image')
            else: el.drop_tree()
        if el.text: el.text=email.sub('[contact email omitted]',el.text)
        if el.tail: el.tail=email.sub('[contact email omitted]',el.tail)
    if node.text: node.text=email.sub('[contact email omitted]',node.text)
    return (esc(node.text) if node.text else '')+''.join(etree.tostring(el,encoding='unicode',method='html') for el in node)
def page(title,body,prefix='',script=False):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'">
<title>{esc(title)} | DocNow Catalog</title><link rel="stylesheet" href="{prefix}assets/catalog.css"><link rel="alternate" type="application/rss+xml" title="DocNow Catalog" href="{prefix}feed.xml"><link rel="icon" type="image/png" href="/images/docnow.png"></head>
<body><header><a class="logo" href="https://www.docnow.io/"><img src="{prefix}images/docnow.png" alt="Documenting the Now"></a><a class="catalog-logo" href="{prefix or './'}"><img src="{prefix}images/catalog.png" alt="Catalog"></a></header>
<main>{body}</main><footer><a href="https://www.docnow.io/">Documenting the Now</a> · <a href="{prefix}feed.xml">RSS</a> · <a href="{prefix}data/datasets.json">Catalog metadata (JSON)</a></footer>{f'<script defer src="{prefix}assets/catalog.js"></script>' if script else ''}</body></html>'''
def write(p,s):
    p=out/p; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(s,encoding='utf-8')
records=[]
for p in sorted((root/'src/datasets').glob('*.md')):
    _,front,md=p.read_text().split('---',2); y=yaml.safe_load(front)
    d={k:y[k] for k in ('title','repository','tweets','subjects','url')}
    d.update(slug=p.stem,added=timestamp(y['added']),published=timestamp(y['published']),creators=[{'name':c['name']} for c in y['creators']],dates=[{k:day(r[k]) for k in ('start','end')} for r in y['dates']],description=desc(md))
    if not safeurl(d['url']): raise ValueError(p)
    original=d['url']
    if urlsplit(original).hostname in ('www.docnow.io','docnow.io') and urlsplit(original).path.startswith('/catalog/datasets/'):
        name=pathlib.PurePosixPath(urlsplit(original).path).name
        if (root/'static/data/datasets'/name).is_file():
            d['url']=base+'/data/datasets/'+name.lower()
    records.append(d)
records.sort(key=lambda d:(d['added'],d['slug']),reverse=True)
def names(d): return ', '.join(c['name'] for c in d['creators'])
def date_text(d): return '; '.join(f"{fmt(r['start'])} – {fmt(r['end'])}" for r in d['dates'])
for d in records:
    url=d['url']; href='../../'+url.removeprefix(base+'/') if url.startswith(base+'/data/datasets/') else url
    fields=[('Repository',esc(d['repository'])),('Repository URL',f'<a href="{esc(href)}">{esc(url)}</a>'),('Creator(s)', '<ul>'+''.join(f'<li>{esc(c["name"])}</li>' for c in d['creators'])+'</ul>'),('Subjects','<ul>'+''.join(f'<li>{esc(s)}</li>' for s in d['subjects'])+'</ul>'),('Dates',esc(date_text(d))),('Number of Tweets',f"{d['tweets']:,}"),('Added',esc(fmt(d['added']))),('Published',esc(fmt(d['published'])))]
    body=f'<p><a href="../../">← Back to catalog</a></p><h1>{esc(d["title"])}</h1><section class="detail"><dl>'+''.join(f'<dt>{k}</dt><dd>{v}</dd>' for k,v in fields)+f'</dl><article><h2>Description</h2>{d["description"]}</article></section><p class="note">This historical record points to a dataset as originally cataloged. Availability and access conditions may have changed.</p>'
    write(pathlib.Path('datasets')/d['slug']/'index.html',page(d['title'],body,'../../'))
def row(d):
    vals=[esc(fmt(d['added'])),esc(date_text(d)).replace('; ','<br>'),f'<a href="datasets/{esc(d["slug"])}/">{esc(d["title"])}</a>',f"{d['tweets']:,}",esc(names(d)),esc(', '.join(d['subjects'])),esc(d['repository'])]
    return f'<tr data-slug="{esc(d["slug"])}">'+''.join(f'<td>{v}</td>' for v in vals)+'</tr>'
subjects=sorted({s for d in records for s in d['subjects']},key=str.casefold)
starts=min(r['start'] for d in records for r in d['dates'])
ends=max(r['end'] for d in records for r in d['dates'])
total=sum(d['tweets'] for d in records)
cols=[('added','Added'),('dates','Date range'),('title','Title'),('tweets','Tweet count'),('creators','Creators'),('subjects','Subjects'),('repository','Repository')]
head=''.join(f'<th scope="col" aria-sort="{ "descending" if k=="added" else "none"}"><button type="button" data-sort="{k}">{label}<span class="arrow">{" ↓" if k=="added" else ""}</span></button></th>' for k,label in cols)
body=f'''<div class="intro">The DocNow Catalog is a historical, collectively curated listing of Twitter datasets, generally shared as Tweet IDs. The catalog is no longer accepting new records. Links and access conditions may have changed, and the <a href="https://github.com/DocNow/hydrator">Hydrator</a> desktop application is no longer maintained.</div>
<h1 id="count" aria-live="polite">{len(records)} Records comprising {total:,} tweets</h1>
<p class="note">Counts are the sum of reported dataset sizes, not a count of unique tweets.</p>
<div id="filters" hidden><label>Subjects<select id="subject"><option value="">All</option>{''.join(f'<option>{esc(s)}</option>' for s in subjects)}</select></label><label>Tweets start<input type="date" id="start" value="{starts}"></label><label>Tweets end<input type="date" id="end" value="{ends}"></label><label class="search">Search<input type="search" id="search" placeholder="Search catalog"></label><button type="button" id="reset">Reset</button></div>
<noscript><p>All records are listed below. Enable JavaScript for interactive filtering and sorting.</p></noscript>
<p class="note">Catalog metadata is available under <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a>. See the <a href="https://github.com/docnow/code-of-conduct#readme">Code of Conduct</a>.</p>
<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody id="records">{''.join(row(d) for d in records)}</tbody></table></div><p id="empty" hidden>No matching records.</p>'''
write(pathlib.Path('index.html'),page('Home',body,script=True))
write(pathlib.Path('data/datasets.json'),json.dumps(records,ensure_ascii=False,indent=2)+'\n')
rss=ET.Element('rss',version='2.0'); channel=ET.SubElement(rss,'channel')
for k,v in [('title','Documenting the Now Tweet Catalog'),('link',base+'/'),('description','Historical catalog of Twitter datasets')]: ET.SubElement(channel,k).text=v
for d in records:
    item=ET.SubElement(channel,'item'); url=base+'/datasets/'+d['slug']+'/'
    for k,v in [('title',d['title']),('link',url),('guid',url),('description',d['description'].replace('../../images/',base+'/images/')+f'<p>Dataset: <a href="{esc(d["url"])}">{esc(d["url"])}</a></p>')]: ET.SubElement(item,k).text=v
    ET.SubElement(item,'pubDate').text=dt.date.fromisoformat(day(d['added'])).strftime('%a, %d %b %Y 00:00:00 GMT')
write(pathlib.Path('feed.xml'),ET.tostring(rss,encoding='unicode',xml_declaration=True))
write(pathlib.Path('admin/index.html'),page('Submissions closed','<h1>Catalog submissions are closed</h1><p>The DocNow Catalog is preserved as a historical resource.</p><p><a href="../">Return to the catalog</a>.</p>','../'))
write(pathlib.Path('404.html'),page('Page not found','<h1>Page not found</h1><p><a href="https://catalog.docnow.io/">Return to the catalog</a>.</p>'))
write(pathlib.Path('.nojekyll'),'')
write(pathlib.Path('CNAME'),'catalog.docnow.io\n')
for f in (root/'static/images').glob('*'):
    (out/'images').mkdir(exist_ok=True); shutil.copy2(f,out/'images'/f.name)
shutil.copy2(root/'src/images/catalog.png',out/'images/catalog.png')
for f in (root/'static/data/datasets').glob('*.csv.gz'):
    (out/'data/datasets').mkdir(parents=True,exist_ok=True);shutil.copy2(f,out/'data/datasets'/f.name.lower())
shutil.copy2(root/'LICENSE',out/'LICENSE')
# Historical API endpoint; intentionally unchanged (107 legacy entries).
shutil.copy2(root/'static/data/datasets.yml',out/'data/datasets.yml')
print(f'Built {len(records)} records, {total:,} tweets')
