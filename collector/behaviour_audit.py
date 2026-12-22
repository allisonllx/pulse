"""Offline audit of the behaviour pilot, with optional local corroboration search."""
import argparse
import json

from . import behaviours as b, semantic
from .luna_benchmark import price
from .monid import save


def search(sample, screened, limit=3):
    # Query all passages, including negatives. Keep each parent at most once.
    topics = list(dict.fromkeys(k.split('-')[0] for k in screened['cells']))
    texts, jobs = [], []
    for t,m,rows in b.cells(sample,topics):
        key = t+'-'+m
        cell = screened['cells'][key]
        if cell['fingerprint']!=b.digest(rows):
            raise ValueError('Search sample differs from discovery')
        leads = [p for p in cell['patterns'] if p['status']!='insufficient']
        if not leads:
            continue
        refs = []
        for r in rows:
            for j,s in enumerate(b.passages(r)):
                refs.append((len(texts),r['url'],j,s))
                texts.append(semantic.mask_places(s))
        for p in leads:
            jobs.append((key,p,refs,len(texts)))
            texts.append(semantic.mask_places(p['claim']))
    if not jobs:
        return []
    vectors = semantic.embed(texts)
    results = []
    for key,p,refs,query in jobs:
        seen = {e['url'] for e in p['evidence']}
        hits = []
        ranked = sorted(refs,key=lambda x:float(vectors[x[0]]@vectors[query]),reverse=True)
        for index,url,j,s in ranked:
            if url in seen:
                continue
            seen.add(url)
            hits.append(dict(url=url,passage=j,text=s,similarity=round(float(vectors[index]@vectors[query]),4)))
            if len(hits)>=limit:
                break
        results.append(dict(cell=key,lead=p['claim'],retrieved=hits))
    return results


def audit():
    output = {}
    for variant in b.VARIANTS:
        run = b.read(b.ROOT/(variant+'.json'))
        cells = run['cells']
        signatures = {k:v['fingerprint'] for k,v in cells.items()}
        if output and signatures!=output['fingerprints']:
            raise ValueError('Variants use different evidence')
        output['fingerprints'] = signatures
        usage = {k:v for k,v in run['usage'].items() if k!='cumulativeEstimatedUSD'}
        output[variant] = dict(proposed=sum(v['proposed'] for v in cells.values()),
                               retained=sum(p['status']!='insufficient' for v in cells.values()
                                            for p in v['patterns']),
                               **usage)
    calls = [b.read(p) for p in (b.ROOT/'calls').glob('*.json')]
    output['cacheTotal'] = dict(requests=len(calls),
                                apiSeconds=round(sum(c['seconds'] for c in calls),3),
                                estimatedUSD=sum(price(c['usage']) for c in calls)/1e8)
    # No raw private text in the shareable results.
    output['markets'] = {k:dict(threads=v['threads'],replies=v['replies'],leads=[
        dict(kind=p['kind'],claim=p['claim'],secondReading=p['secondReading'],status=p['status'],
             sources=[{field:e[field] for field in ('channel','arm','url')} for e in p['evidence']])
        for p in v['patterns']]) for k,v in cells.items()}
    return output


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--search',action='store_true',help='Requires local multilingual MiniLM weights')
    args = parser.parse_args()
    summary = audit()
    if args.search:
        hits = search(b.read(b.SAMPLE/'sample.json'),b.read(b.ROOT/'edit.json'))
        save(b.ROOT/'retrieved.json',hits)
        summary['exploratorySearch'] = [dict(cell=h['cell'],candidate=h['lead'],
            nearest=[dict(url=r['url'],similarity=r['similarity']) for r in h['retrieved']]) for h in hits]
    (b.ROOT/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
