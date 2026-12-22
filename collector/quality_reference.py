"""Score earlier accepted leads separately, with no new discovery or rule changes."""
import argparse
import json

import httpx

from .insight_quality import ROOT, b, check_lock, evaluate, exp


def replay(model):
    check_lock()
    old = b.read(exp.ROOT/'challenge.json')
    if old['variant']!='challenge':
        raise ValueError('Expected prior challenge run')
    sample = b.read(b.SAMPLE/'sample.json')
    results = []
    for t,m,rows in b.cells(sample,b.read(exp.CONFIG)['topics']):
        key = t+'-'+m
        cell = old['cells'][key]
        if b.digest(rows)!=cell['fingerprint']:
            raise ValueError('Earlier evidence changed')
        for entry in cell['entries'].values():
            p = entry['accepted']
            if p:
                results.append(dict(cell=key,claim=p['claim'],kind=p['kind'],
                                    quality=evaluate(model,rows[0]['subject'],entry)))
    return dict(referenceOnly=True,results=results,usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Permit paid Luna cache misses')
    args = parser.parse_args()
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = replay(exp.Model(client,ROOT/'reference'/'calls',args.live))
    (ROOT/'reference.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
