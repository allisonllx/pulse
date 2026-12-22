"""Apply the single-account check to facts already extracted by the previous verifier."""
import argparse
import httpx

from . import hypothesis_discovery as h


def candidates(cell):
    """First directly supported observation per thread in original processing order."""
    seen = set()
    for entry in cell['entries'].values():
        for attempt in (entry,entry.get('retry')):
            if not attempt:
                continue
            for ref in attempt['observations']:
                key = h.b.url_key(ref['url'])
                if ref['direct'] and key not in seen:
                    seen.add(key)
                    yield ref


def control(model,topic):
    h.check_lock()
    old = h.b.read(h.quality.ROOT/topic/'results.json')
    sample = h.b.read(h.b.SAMPLE/'sample.json')
    cells = {}
    for t,m,rows in h.b.cells(sample,[topic]):
        key = t+'-'+m
        cell = old['cells'][key]
        if h.b.digest(rows)!=cell['fingerprint']:
            raise ValueError('Changed sample')
        by_url = {r['url']:r for r in rows}
        seeds = []
        for ref in candidates(cell):
            row = by_url[ref['url']]
            decision = h.checks.check_source(model,row,ref['passage'],ref['role'],ref['fact'])
            seed = dict(kind=ref['role'],fact=ref['fact'],validation=decision)
            if decision['direct']:
                seed['interest'] = h.rank(model,rows,ref['role'],ref['fact'],[ref])
            seeds.append(seed)
        cells[key] = dict(fingerprint=cell['fingerprint'],seeds=seeds)
    return dict(cells=cells,usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=h.TOPICS)
    parser.add_argument('--live',action='store_true',help='Use the remaining per-topic budget')
    args = parser.parse_args()
    path = h.ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = control(h.exp.Model(client,path/'calls',args.live),args.topic)
    h.save(path/'control.json',result)
    print(result['usage'])
