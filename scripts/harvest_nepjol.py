#!/usr/bin/env python3
"""Bounded Crossref citation-metadata pilot for Nepal Journals Online; no full-text downloads.
Review each source/license before future redistribution. Output intentionally links to publisher.
"""
import argparse, json, re, time, unicodedata, urllib.parse, urllib.request
from pathlib import Path

ROOT = 'https://api.crossref.org/prefixes/10.3126/works'
RESEARCH = 'https://yobook-api.vercel.app/api/research'
UA = 'BitLibrary scholarly metadata pilot/1.0 (bounded discovery)'
def get_json(endpoint, params):
    url = endpoint+'?'+urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={'User-Agent':UA,'Accept':'application/json'})
    with urllib.request.urlopen(request, timeout=35) as response:
        return json.load(response)
def norm(s):
    return re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',str(s or '')).casefold()).strip()
def map_record(row):
    doi=str(row.get('DOI','')).strip().lower()
    title=(row.get('title') or [''])[0].strip()
    journal=(row.get('container-title') or [''])[0].strip()
    authors=[' '.join(filter(None,[a.get('given'),a.get('family')])).strip() or a.get('name','') for a in row.get('author',[])]
    authors=[a for a in authors if a]
    year=str(((row.get('published') or {}).get('date-parts') or [[]])[0][0]) if ((row.get('published') or {}).get('date-parts') or [[]])[0] else ''
    if not (doi.startswith('10.3126/') and title and journal and authors and year): return None
    if re.match(r'^(editorial|front matter|table of contents|cover page|editorial board|contents|erratum|correction)\b',title,re.I): return None
    urls=[l.get('URL','') for l in row.get('link',[]) if l.get('content-type')=='application/pdf' and l.get('URL','').startswith('https://www.nepjol.info/')]
    # Crossref links can be restricted to text-mining usage, so retain the landing page instead.
    source_url=re.sub(r'/article/download/(\d+)/.*$',r'/article/view/\1',urls[0]) if urls else 'https://doi.org/'+doi
    license_metadata=[l for l in row.get('license',[]) if l.get('URL')]
    return {'id':'nepjol-doi-'+doi.replace('/','-'),'title':title,'author':'; '.join(authors),'source':'nepjol','sourceUrl':source_url,'doi':doi,'category':'Journal Article','subcategory':journal,'journal':journal,'publisher':row.get('publisher') or journal,'publishedYear':year,'keywords':[journal,doi,'Journal Article','NepJOL'],'licenseMetadata':license_metadata,'linkOnly':True}
def dedup_key(item):
    return (norm(item.get('title')),str(item.get('publishedYear',''))[:4])
def run(limit, output):
    payload=get_json(ROOT,{'filter':'type:journal-article','rows':min(limit*3,100),'select':'DOI,title,author,container-title,published,publisher,license,URL,link'})
    records=[]; checks=[]; seen=set()
    for row in payload['message']['items']:
        item=map_record(row)
        if item is None or item['doi'] in seen: continue
        # Use whole-title word search against live research corpus; fail closed when unavailable.
        query=' '.join(norm(item['title']).split()[:8])
        if not query: continue
        try:
            result=get_json(RESEARCH,{'q':query,'limit':200,'full':'true'})
            total=result['meta']['total']
            if total>200:
                checks.append({'doi':item['doi'],'status':'held: too many search matches','total':total}); continue
            hit=[d for d in result['data'] if (str(d.get('doi','')).casefold()==item['doi'] or norm(d.get('title'))==norm(item['title']) or str(d.get('sourceUrl','')).rstrip('/')==item['sourceUrl'].rstrip('/'))]
            if hit: checks.append({'doi':item['doi'],'status':'held: exact DOI/title/source collision','ids':[d.get('id') for d in hit]}); continue
            checks.append({'doi':item['doi'],'status':'clear: live word query + exact comparison','query':query,'matches':total})
        except Exception as error:
            checks.append({'doi':item['doi'],'status':'held: existing catalog check unavailable','error':str(error)}); break
        if dedup_key(item) in {dedup_key(r) for r in records}: continue
        seen.add(item['doi']); records.append(item)
        print(len(records),item['doi'],item['title'],flush=True)
        if len(records)>=limit: break
        time.sleep(.7)
    output.mkdir(parents=True,exist_ok=True)
    (output/'nepjol_journal_articles.json').write_text(json.dumps(records,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    (output/'harvest_evidence.json').write_text(json.dumps({'crossref_total':payload['message']['total-results'],'pilot_records':len(records),'checks':checks,'source':ROOT,'catalog':RESEARCH,'retrieved_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--limit',type=int,default=12);parser.add_argument('--output',type=Path,default=Path('.')); args=parser.parse_args()
    if not 1<=args.limit<=30: parser.error('pilot limit must be 1–30')
    run(args.limit,args.output)
