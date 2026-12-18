"""Résumé local borné de sources textuelles. Ne charge ni ressources ni JavaScript."""
from collections import Counter
from html.parser import HTMLParser
import argparse, json, re
from pathlib import Path

class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip=0
        self.content=[]
        self.css=[]
        self.style=False

    def handle_starttag(self,tag,attrs):
        if tag in ('script','svg','template','noscript'):self.skip+=1
        if self.skip:return
        if tag=='style':self.style=True
        a=dict(attrs)
        if 'style' in a:self.css.append(a['style'] or '')
        if tag=='img':self.content.append(a.get('alt') or '')
        if tag=='meta' and a.get('name')=='description':
            self.content.append(a.get('content') or '')

    def handle_endtag(self,tag):
        if tag in ('script','svg','template','noscript'):self.skip=max(0,self.skip-1)
        if tag=='style':self.style=False

    def handle_data(self,data):
        if not self.skip:
            (self.css if self.style else self.content).append(data)

def summary(file):
    s=file.read_text(encoding='utf-8',errors='replace')
    s=re.sub(r'data:[^\s"\'()<>]+|[a-zA-Z0-9+/=_-]{120,}', ' ',s,flags=re.I)
    if file.suffix.lower() in ('.html','.htm','.md'):
        page=Page()
        page.feed(s)
        s='\n'.join(page.content)
        css='\n'.join(page.css)
    elif file.suffix.lower()=='.json':
        d=json.loads(s)
        if isinstance(d,dict):
            return json.dumps({k:(dict(count=len(v),first=v[:4]) if isinstance(v,list) else v)
                for k,v in d.items()},ensure_ascii=False)
        return str(d)[:1800]
    else:css=s
    hexes=Counter(h.lower() for h in re.findall(r'#[0-9a-fA-F]{3,8}\b',css))
    fonts=re.findall(r'font-family\s*:\s*([^;}\n]{1,96})',css,re.I)
    lines=list(dict.fromkeys(' '.join(t.split())[:220] for t in s.splitlines() if t.strip()))
    return '\n'.join([' '.join(k for k,_ in hexes.most_common(10)),
                     ' | '.join(list(dict.fromkeys(fonts))[:5]), *lines]).strip()

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('file',type=Path)
    p.add_argument('--find',default='')
    a=p.parse_args()
    result=summary(a.file)
    if a.find:
        result='\n'.join(line for line in result.splitlines() if a.find.casefold() in line.casefold())
    print(result[:1500]+(' […]' if len(result)>1500 else ''))
