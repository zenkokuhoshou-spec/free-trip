CFG = {"host":"travel.isekai-kuji.com","nav":True,"archives":[],"expected":["自由旅行","旅行計画"]}

from pathlib import Path
import re, hashlib, json, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urlparse, unquote
import sys, tempfile, subprocess

def read(p):
    return p.read_bytes().decode("utf-8-sig")
def write(p, s, old):
    if s != old:
        p.write_bytes(s.encode("utf-8"))
def digest_scripts(s):
    return [hashlib.sha256(z.encode("utf-8")).hexdigest() for z in re.findall(r"<script\b[^>]*>.*?</script\s*>", s, flags=re.I|re.S)]
def modify(p, archive=False):
    old=read(p)
    before_scripts=digest_scripts(old)
    match=re.search(r"</head\s*>",old,flags=re.I)
    assert match, f"head unavailable: {p}"
    idx=match.start()
    head=old[:idx]
    meta_re=r'<meta\b(?=[^>]*\bname\s*=\s*["\']robots["\'])[^>]*>'
    prior=re.findall(meta_re,head,flags=re.I)
    # Legacy snapshots are preserved as files, but head metadata is not allowed to advertise them as current.
    target='<meta name="robots" content="noindex,follow">' if archive else '<meta name="robots" content="index,follow">'
    head=re.sub(meta_re,"",head,flags=re.I)
    head += "\n"+target+"\n"
    if not archive:
        canon_re=r'<link\b(?=[^>]*\brel\s*=\s*["\']canonical["\'])[^>]*>'
        head=re.sub(canon_re,"",head,flags=re.I)
        head += '<link rel="canonical" href="https://'+CFG["host"]+'/">\n'
    out=head+old[idx:]
    if not archive and CFG["nav"]:
        marker='id="quality-guides-nav-20261224"'
        if marker not in out:
            body=re.search(r"<body\b[^>]*>",out,flags=re.I)
            assert body, "body missing"
            nav='<nav id="quality-guides-nav-20261224" aria-label="サイトの実践ガイド" style="box-sizing:border-box;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px 14px;max-width:900px;width:calc(100% - 24px);margin:12px auto;padding:10px 14px;background:#fff;color:#26413a;border:1px solid #cedcd7;border-radius:12px;font:15px/1.6 system-ui,sans-serif;flex-shrink:0"><span>使い方・計画のヒント</span><a href="/guides/" style="color:#245e4c;font-weight:700;text-decoration:underline">実践ガイドを読む</a></nav>'
            out=out[:body.end()]+nav+out[body.end():]
    assert digest_scripts(out)==before_scripts, "existing scripts changed"
    if not archive:
        assert "index,follow" in out[:out.lower().index("</head")]
        for word in CFG["expected"]:
            assert word in out, f"expected feature text missing: {word}"
    write(p,out,old)
    print(f"PATCH {p}: existing script blocks preserved ({len(before_scripts)}); robots previous={prior[:3]}")

class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.title=False;self.h1=0;self.urls=[];self.canonical=[];self.robots=[]
    def handle_starttag(self,tag,attrs):
        d=dict(attrs)
        if tag=="title":self.title=True
        if tag=="h1":self.h1+=1
        if tag=="a" and "href" in d:self.urls.append(d["href"])
        if tag=="link" and d.get("rel")=="canonical":self.canonical.append(d.get("href"))
        if tag=="meta" and d.get("name")=="robots":self.robots.append(d.get("content"))

modify(Path("index.html"))
for name in CFG["archives"]:
    p=Path(name)
    assert p.exists(), name
    modify(p,True)
root=Page();root.feed(read(Path("index.html")))
assert root.title and root.canonical == ["https://"+CFG["host"]+"/"]
assert root.robots == ["index,follow"], root.robots
assert not CFG["nav"] or "/guides/" in root.urls
ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
locs=[x.text for x in ET.parse("sitemap.xml").findall("s:url/s:loc",ns)]
assert len(locs)==len(set(locs)) and locs[0]=="https://"+CFG["host"]+"/"
def locate(path):
    if path.endswith("/"):return Path(path.lstrip("/"))/"index.html"
    f=Path(path.lstrip("/"))
    return f if f.exists() else Path(str(f)+".html")
for url in locs:
    parsed=urlparse(url);assert parsed.scheme=="https" and parsed.netloc==CFG["host"]
    p=locate(parsed.path);assert p.exists(),str(p)
    if parsed.path=="/":continue
    parser=Page();parser.feed(read(p));assert parser.title and parser.h1==1 and parser.canonical,p
    for href in parser.urls:
        if href and href.startswith("/") and not href.startswith("//"):
            path=urlparse(href).path
            assert locate(path).is_file(), f"broken internal link {p}: {href}"
    print("PAGE OK",p)
assert "Sitemap: https://"+CFG["host"]+"/sitemap.xml" in Path("robots.txt").read_text()
print("STATIC VALIDATION PASSED",len(locs),"URLs")
