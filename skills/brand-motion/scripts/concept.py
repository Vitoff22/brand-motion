"""Art direction, campaign history and variable scene timing."""
import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from PIL import Image

# Background, ink, accent, camera amplitude, treatment and preferred entrance.
STYLES = {
    "ondee": ("132A2C","F1F8EA","B9EBD4",.7,"wave","liquid"),
    "minimal": ("F4F4F2","151722","4743DF",.5,"clean","mask"),
    "glass": ("121B39","FEFAFF","85EEFC",.9,"lens","liquid"),
    "3d": ("0B0B12","F5F5FB","C0B9FF",1.3,"metal","zoom"),
    "type": ("2311B1","FFFFFF","DFFF49",1.1,"type","zoom"),
    "luxury": ("130F0D","FAF3E4","E7BC82",.35,"gold","mask"),
    "swiss": ("F9F6EE","151514","D03717",.6,"grid","slide"),
    "brutal": ("DAFA38","141315","481898",1.5,"block","slide"),
    "cinema": ("0D161A","FBF4E0","F2A57C",1.45,"film","mask"),
    "social": ("120D23","FFFFFF","FF868D",1.25,"dots","zoom"),
    "tech": ("060D21","EDF5FF","68D6FF",1.2,"field","morph")
}
KEYS = dict(ondee="water pluie nature calme sleep", minimal="santé health productivity notes",
            glass="ios design verre", tech="crypto data finance ai fintech", luxury="parfum premium luxe",
            cinema="voyage film travel", brutal="sport music game", swiss="architecture studio",
            social="social shopping", type="editorial typography", **{"3d":"device hardware phone"})

class Site(HTMLParser):
    def __init__(self):
        super().__init__()
        self.copy = []
        self.skip = 0
    def handle_starttag(self,tag,attrs):
        if tag in ("script","style"):
            self.skip += 1
        if tag=="meta" and dict(attrs).get("name")=="description":
            self.copy.append(dict(attrs).get("content") or "")
    def handle_endtag(self,tag):
        if tag in ("script","style"):
            self.skip = max(0,self.skip-1)
    def handle_data(self,data):
        if not self.skip:
            self.copy.append(data.strip())

def inspect(site,logo):
    text = site.read_text(encoding="utf-8",errors="ignore") if site else ""
    parser = Site()
    parser.feed(text)
    colors = Counter(re.findall(r"#([0-9a-fA-F]{6})\b",text.upper()))
    if logo:
        img = Image.open(logo).convert("RGBA")
        img.thumbnail((96,96))
        colors.update("%02X%02X%02X"%(r,g,b) for r,g,b,a in img.getdata() if a>180)
    return dict(copy=" ".join(" ".join(parser.copy).split())[:700],
                fonts=list(dict.fromkeys(re.findall(r"font-family\s*:\s*([^;}]{1,90})",text)))[:4],
                colors=list(dict(colors.most_common(6))))

def concepts(c,memory):
    words = set(re.findall(r"\w+",(c.get("sector","")+" "+c.get("identity",{}).get("copy","")).lower()))
    def fit(s):
        return len(words.intersection(KEYS[s].split()))*3 + (s==memory.get("style", "minimal"))
    styles = sorted(STYLES,key=fit,reverse=True)
    if c["style"]!="auto":
        styles = [c["style"]]+[s for s in styles if s!=c["style"]]
    ideas = []
    for i,hook in enumerate(c["hooks"]):
        style = styles[i]
        move = STYLES[style][-1]
        opening = ("result","question","gesture")[i]
        order = ["hook","proof","action","brand"]
        if c.get("goal")=="demo":
            order = ["hook","action","proof","brand"]
        elif c.get("goal")=="launch":
            order.insert(1,"name")
        elif c.get("goal")=="conversion":
            order.insert(-1,"cta")
        if i==1:
            order[1:-1] = reversed(order[1:-1])
        if i==2 and len(order)>3:
            order.pop(1)
        if c["duration"]<=6:
            order = ["hook","action" if i==2 else "proof","brand"]
        if c.get("loop"):
            order.append("loop")
        custom = c.get("scenes",[])
        structure = [r["id"] for r in custom] or order
        # Store only categories and hashes, never custom client copy.
        code = hashlib.sha256(json.dumps(structure).encode()).hexdigest()[:12]
        motion = [r.get("move",move) for r in custom] or [move]
        camera = [r.get("rotation",0) for r in custom] or [STYLES[style][3]]
        sounds = [r.get("fx","auto") for r in custom]+[c.get("signature","signature")]
        fingerprint = [opening,code,motion,camera,style,c.get("palette",list(STYLES[style][:3])),sounds]
        match = max((sum(a==b for a,b in zip(fingerprint,f))/len(fingerprint)
                     for f in memory.get("history",[])[-20:]),default=0)
        ideas.append(dict(hook=hook,style=style,order=order,transition=move,similarity=round(match,2),
                          fingerprint=fingerprint))
    selected = 0 if c.get("repeat") or c["style"]!="auto" else min(range(3),key=lambda j:ideas[j]["similarity"]+.12*j)
    return dict(selected=selected,ideas=ideas)

def timeline(c,score,idea,lang):
    words = c["copy"][lang]
    rows = c.get("scenes") or [dict(id=k) for k in idea["order"]]
    rows = [dict(r) for r in rows]
    if c.get("loop") and rows[-1]["id"]!="loop":
        rows.append(dict(id="loop"))
    duration = c["duration"]
    tempo = c["rhythm"]
    span = dict(tranquille=.95,normal=.54,dynamique=.32)[tempo]
    total = sum(r.get("weight",1) for r in rows)
    at = 0
    plan = []
    # Redistribute automatic holds around phrase boundaries without shortening
    # a reading window below 72% of its initial allocation.
    ends = []
    edge = 0.
    for j,row in enumerate(rows):
        edge += duration*row.get("weight",1)/total
        target = edge
        if not c.get("scenes") and j<len(rows)-1:
            room = duration/total*.14
            changes = [t-span for t,k in score["sections"]
                       if k in ("break","drop","rise") and abs(t-span-edge)<room]
            if changes:
                target=min(changes,key=lambda x:abs(x-edge))
        ends.append(target)
    for i,row in enumerate(rows):
        role = row["id"]
        width = ends[i]-at
        target = at + min(width*.43,span)
        candidates = [(abs(t-target)-.085*v-.06*(k=="kick"),t,k) for t,k,v in score["hits"]
                      if at+.12<t<at+.67*width and abs(t-target)<min(.38,width*.3)]
        candidates += [(abs(t-target)-.29,t,k) for t,k in score["sections"]
                       if at+.15<t<at+.62*width and k in ("break","drop") and abs(t-target)<.45]
        contact,source = min(candidates)[1:] if candidates else (target,"free")
        manual = row.get("contact",c.get("vocals",{}).get(role))
        if manual is not None:
            contact,source = manual,"manual"
        if not at<contact<at+width or width<.25:
            raise ValueError(f"Vérifier la durée et le contact de {role}")
        text = words["hooks"][c["variant"]] if role=="hook" else words.get(role,c["brand"] if role in ("name","brand") else "")
        if role=="loop":
            text = plan[0]["text"]
        default = c.get("signature","signature") if role=="brand" else ["impact","tap","sweep","ping"][i%4]
        if tempo=="tranquille" and role!="brand":
            default = "soft" if not i else "none"
        if role=="loop":
            default = "none"
        row.update(text=row.get("text",text),start=round(at,6),end=round(at+width,6),
                   contact=round(contact,6),source=source,fx=row.get("fx",default),
                   move=row.get("move",idea["transition"]))
        plan.append(row)
        at += width
    if c.get("loop"):
        first = plan[0]
        for k in ("shape","media","text","scale","rotation","position"):
            if k in first:
                plan[-1][k]=first[k]
    return plan
