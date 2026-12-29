"""Fill missing catalog book covers with metadata artwork or verified official links.

Artwork is a catalog illustration, not the publisher's cover. No PDF is fetched
or rehosted. Set --official-links to a reviewed JSONL mapping of source images.
Install Pillow with libraqm and Poppins Bold/Regular (Devanagari+Latin), then
provide fonts with --bold-font and --regular-font if paths differ. Original
cover URLs, nested papers, excluded IDs, and non-cover metadata are untouched.
"""
import argparse
import csv
import hashlib
import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, features

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_FONT = Path("/usr/share/fonts/truetype/artifacts/poppins")
HELPERS = {"gradewise_audio_links.json", "tucl_thesis_dissertations.json", "tu_reports.json",
           "pustakalaya_duplicates.json", "all_books.json"}
TEST_RECORD_IDS = {
    "bccampus-lauriaesophtest", "bccampus-openeducationinfo", "bccampus-test", 
    "bccampus-test1235679", "bccampus-testharp", "bccampus-mcluhantest",
}

SIZE = (640, 960)
PALETTES = {
    "Textbook": [("#15343c", "#0d766c", "#94e6ce"), ("#172f58", "#355cce", "#a9cdf6"),
                 ("#432646", "#89537d", "#f2bdda"), ("#34351b", "#6d7523", "#e7e5a1")],
    "Question Papers": [("#142f4d", "#2368a5", "#a6d8ff"), ("#303350", "#6466b7", "#d4cdff"),
                        ("#193d3b", "#228675", "#a4f0d6")],
    "Teaching Materials": [("#453142", "#a35671", "#f8c7dc"), ("#3e3524", "#a76f37", "#f3d6a0")],
    "Course Materials": [("#153b40", "#168a82", "#b3f4de"), ("#23413e", "#508e6f", "#c1e6bd")],
    "Study Materials": [("#16374b", "#23788a", "#91e0e6"), ("#343452", "#6657a5", "#d8ccff"),
                        ("#244332", "#3c8a65", "#afe3cb")],
}
SOURCE_LABELS = {"open-textbook-library":"Open Textbook Library","cdc-official":"Curriculum Development Centre",
    "cdc-library":"CDC Library Nepal","cehrd-learning":"CEHRD Learning Nepal","bccampus":"BCcampus Open Publishing",
    "nhpc-licensing-official":"Nepal Health Professional Council","nnc-licensing-official":"Nepal Nursing Council",
    "npc-licensing-official":"Nepal Pharmacy Council","mucl-question-papers":"Mid-West University",
    "vishwapremi-neb-past-papers":"NEB / Vishwapremi archive","psc-official-past-papers":"Public Service Commission",
    "ctevt-nepal-scan-archive":"CTEVT exam archive","SL":"Shisir Library","neb-official":"National Examination Board",
    "cdc-model-questions":"Curriculum Development Centre","nirmalr-ctevt-past-papers":"CTEVT exam archive",
    "educatenepal-past-papers":"Educate Nepal","fwu-past-papers":"Far Western University",
    "nrb-official-papers":"Nepal Rastra Bank","bankinggyan-past-papers":"Banking Gyan",
    "mtu-model-questions":"Manmohan Technical University","tu-cdft-model-questions":"Tribhuvan University CDFT",
    "stmarys-past-papers":"St Mary’s archive","nwa-pokhara-past-papers":"Pokhara University"}
def clean(v):
    if isinstance(v,list): v=", ".join(map(str,v))
    return re.sub(r"\s+", " ", str(v or "")).strip()

def missing(v):
    return not clean(v)

def needs_cover(v):
    return missing(v) or bool(re.fullmatch(
        r"https://opentextbc\.ca/(?:[^/?]+/)?wp-content/plugins/pressbooks/assets/dist/images/default-book-cover\.jpg",
        clean(v)))

def is_held(row):
    # The catalog intentionally removed misleading files and artwork from held
    # original-exam records. Never give these an implied verified cover.
    return (row.get("id") in TEST_RECORD_IDS or
            clean(row.get("verificationStatus")).lower().startswith("held") or
            clean(row.get("accessType")).lower() == "source-only" and
            "unverified" in clean(row.get("classification")).lower())

def catalogs(root):
    data=root/"data"
    paths=[data/"all_books.json"]
    for r,_,files in os.walk(data):
        paths.extend(Path(r)/f for f in sorted(files) if f.endswith(".json") and f not in HELPERS)
    records={}; entries=defaultdict(list); loaded={}
    for path in paths:
        if not path.is_file(): continue
        arr=json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(arr,list): continue
        loaded[path]=arr
        for row in arr:
            if not isinstance(row,dict) or not row.get("id") or row.get("source")=="tu":continue
            ident=row["id"]
            entries[ident].append((path,row))
            records.setdefault(ident,row)
    excluded=set(json.loads((data/"pustakalaya_duplicates.json").read_text()))
    return {i:r for i,r in records.items() if i not in excluded}, entries, loaded

def color(value):
    return tuple(int(value[i:i+2],16) for i in (1,3,5))

def palette(row):
    options=PALETTES.get(row.get("category"),PALETTES["Textbook"])
    return options[int(hashlib.sha256(row["id"].encode()).hexdigest()[:8],16)%len(options)]

def make_font(path,size):
    return ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.RAQM)

def text_len(draw,txt,font):
    return draw.textlength(txt,font=font)

def split_words(draw, text, font, width):
    # Never split a Devanagari cluster. Fit by word and reduce font size first.
    words=text.split()
    lines=[]; line=""
    for w in words:
        proposed=f"{line} {w}".strip()
        if not line or text_len(draw,proposed,font)<=width:
            line=proposed
        else: lines.append(line);line=w
    if line: lines.append(line)
    return lines

def fit(draw,text,fontpath,width,area,start=58,minsize=25,max_lines=8):
    for size in range(start,minsize-1,-1):
        f=make_font(fontpath,size); lines=split_words(draw,text,f,width)
        step=round(size*1.33)
        if len(lines)<=max_lines and len(lines)*step<=area and all(text_len(draw,t,f)<=width for t in lines):
            return f,lines,step
    raise ValueError(f"Cannot fit text without truncation: {text!r}")

def line(draw,text,pos,fontpath,max_size,width,fill):
    f,ls,step=fit(draw,text,fontpath,width,180,start=max_size,minsize=15,max_lines=2)
    x,y=pos
    for t in ls:draw.text((x,y),t,fill=fill,font=f,anchor="lt"); y+=step
    return y

def design(row,bold,regular):
    primary,accent,pale=palette(row); p=color(primary); a=color(accent); pp=color(pale)
    img=Image.new("RGB",SIZE); d=ImageDraw.Draw(img)
    for y in range(960):
        t=y/960
        c=tuple(round(p[i]*(1-t*.54)+a[i]*t*.54) for i in range(3))
        d.line((0,y,640,y),fill=c)
    # Graphic wave derived from the existing question-paper collection visual language.
    d.polygon([(0,742),(70,718),(145,725),(215,757),(300,780),(390,767),(490,720),(560,688),(640,674),(640,960),(0,960)],fill=a)
    # Quiet line accents and a thin vertical spine keep the cover legible at 2:3.
    d.rectangle((0,0,16,960),fill=p)
    d.rectangle((48,54,104,64),fill=pp)
    cat=clean(row.get("category")) or "Resource"
    kind=clean(row.get("materialType"))
    if cat=="Question Papers":
        label="MODEL QUESTIONS" if "model" in kind.lower() else "QUESTION PAPERS"
    elif cat=="Study Materials":
        label="LICENSING STUDY MATERIAL" if "licensing" in kind.lower() else "STUDY MATERIAL"
    else:
        label=(kind or cat).upper()
        if len(label)>39:label=cat.upper()
    d.text((48,83),label,font=make_font(bold,25 if len(label)<26 else 20),fill=pp,anchor="lt")
    provider=SOURCE_LABELS.get(row.get("source"),clean(row.get("publisher")) or clean(row.get("source")))
    line(d,provider,(48,128),regular,27,544,"#e7eef4")
    title=clean(row.get("title"))
    # The top label and source give syllabus context; use its exact program as
    # the main heading only when the source supplied that metadata explicitly.
    if row.get("source")=="nhpc-licensing-official" and clean(row.get("program")):title=clean(row["program"])
    f,ls,step=fit(d,title,bold,544,345,start=68,minsize=23)
    y=216
    for t in ls:d.text((48,y),t,font=f,fill="white",anchor="lt");y+=step
    # Original, neutral book/document icon. No copied publisher art or logo.
    glyph_top=606
    d.rounded_rectangle((100,glyph_top+22,484,glyph_top+188),radius=21,fill="#e4e9ec",outline=p,width=3)
    d.rounded_rectangle((84,glyph_top,468,glyph_top+165),radius=19,fill="#fafcfb",outline=p,width=3)
    if cat=="Textbook":
        d.rounded_rectangle((111,glyph_top+25,442,glyph_top+138),radius=12,fill="#ecf1f1")
        d.line((276,glyph_top+29,276,glyph_top+136),fill=a,width=4)
        for dx in (0,145):
            for i in range(4):
                x=132+dx; yy=glyph_top+48+i*20
                d.rounded_rectangle((x,yy,x+111-i*5,yy+5),radius=3,fill="#b9c9cb")
    else:
        for i,w in enumerate((244,281,254,192)):
            yy=glyph_top+30+i*28
            d.rounded_rectangle((122,yy,122+w,yy+9),radius=4,fill="#b7c6ce")
    papers=len(row.get("question_papers") or [])
    grade=clean(row.get("grade"))
    if papers:
        d.ellipse((427,663,570,806),fill="#fffdf6",outline=p,width=3)
        d.text((498,713),str(papers),font=make_font(bold,48),fill=p,anchor="mm")
        d.text((498,758),"PAPERS",font=make_font(bold,17),fill=p,anchor="mm")
    elif grade:
        d.ellipse((427,663,570,806),fill="#fffdf6",outline=p,width=3)
        dtxt=grade.replace("Grade ","").replace("Class ","")
        d.text((498,713),dtxt,font=make_font(bold,43 if len(dtxt)<4 else 24),fill=p,anchor="mm")
        d.text((498,758),"GRADE",font=make_font(bold,17),fill=p,anchor="mm")
    year=clean(row.get("editionYearBS") or row.get("year") or row.get("editionYear"))
    if year and (row.get("editionYearBS") or row.get("yearCalendar")=="BS"):year+=" BS"
    elif year and row.get("yearCalendar")=="AD":year+=" AD"
    meta=year or {"Textbook":"Educational text","Teaching Materials":"Teaching resource","Study Materials":"Study resource","Question Papers":"Exam resources"}.get(cat,"Learning resource")
    line(d,meta,(48,818),bold,25,544,"white")
    d.text((48,857),"YOBOOK  •  GENERATED CATALOG COVER",font=make_font(bold,17),fill="#f2f8f7",anchor="lt")
    return img

def read_official_links(path):
    if not path:return {}
    out={}
    for l in Path(path).read_text(encoding="utf-8").splitlines():
        if not l.strip(): continue
        r=json.loads(l)
        if (r.get("status")=="verified original link" and r.get("coverUrl","").startswith("https://open.umn.edu/")
                and r.get("license") and r.get("sourceUrl","").startswith("https://open.umn.edu/opentextbooks/textbooks/")):
            out[r["id"]]=r
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--bold-font",type=Path,default=DEFAULT_FONT/"Poppins_700Bold.ttf")
    p.add_argument("--regular-font",type=Path,default=DEFAULT_FONT/"Poppins_400Regular.ttf")
    p.add_argument("--official-links",type=Path)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--apply",action="store_true",help="write local assets and data (default audit only)")
    args=p.parse_args()
    if not features.check("raqm"): raise RuntimeError("Pillow needs libraqm for Nepali shaping")
    active,entries,loaded=catalogs(args.root)
    official=read_official_links(args.official_links)
    manifest=[]; changed=set(); missing_dir=args.root/"data/covers/catalog-generated"
    for ident,row in active.items():
        old=row.get("coverUrl")
        if not needs_cover(old) or is_held(row):continue
        duplicate_valid=any(not needs_cover(r.get("coverUrl")) for _,r in entries[ident])
        if duplicate_valid:
            raise ValueError(f"{ident}: alternate source has a cover; review manually")
        recovered=official.get(ident)
        if recovered and recovered.get("title")==row.get("title") and recovered.get("sourceUrl")==row.get("sourceUrl") and row.get("source")=="open-textbook-library":
            cover=recovered["coverUrl"]; typ="source-image-link"
        else:
            safe=re.sub(r"[^a-zA-Z0-9_-]+","-",ident).strip("-")[:100]
            name=f"{safe}-{hashlib.sha256(ident.encode()).hexdigest()[:8]}.jpg"
            cover=f"/covers/catalog-generated/{name}";typ="generated-catalog-artwork"
            if args.apply:
                missing_dir.mkdir(parents=True,exist_ok=True)
                design(row,args.bold_font,args.regular_font).save(missing_dir/name,quality=86,optimize=True,subsampling=2)
        files=[str(path.relative_to(args.root)) for path,_ in entries[ident]]
        manifest.append({"id":ident,"title":row.get("title"),"source":row.get("source"),"category":row.get("category"),
                         "original":old or "", "reason":"empty cover" if missing(old) else "generic Pressbooks placeholder",
                         "newCoverUrl":cover,"coverType":typ,"sourceUrl":row.get("sourceUrl"),"files":"; ".join(files)})
        if args.apply:
            for path,rec in entries[ident]:
                if needs_cover(rec.get("coverUrl")) and not is_held(rec):
                    rec["coverUrl"]=cover
                    rec["coverType"]=typ
                    if typ=="source-image-link":rec["coverSourceUrl"]=rec.get("sourceUrl")
                    changed.add(path)
    if args.apply:
        for path in sorted(changed):
            # Preserve existing catalog formatting and newline style.
            original=path.read_text(encoding="utf-8")
            replacement=json.dumps(loaded[path],ensure_ascii=False,indent=2)
            if original.endswith("\n"):replacement+="\n"
            path.write_text(replacement,encoding="utf-8")
    args.manifest.parent.mkdir(parents=True,exist_ok=True)
    with args.manifest.open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=["id","title","source","category","original","reason","newCoverUrl","coverType","sourceUrl","files"])
        writer.writeheader();writer.writerows(manifest)
    print("Candidates:",len(manifest),"active:",len(active),"by category:",dict(Counter(r["category"] for r in manifest)))
    print("Types:",dict(Counter(r["coverType"] for r in manifest)),"changed files:",len(changed))

if __name__=="__main__":main()
