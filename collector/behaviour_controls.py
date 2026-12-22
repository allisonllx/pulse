"""Diagnostic statements only. Never used for discovery, revision or ranking."""
import argparse
from pathlib import Path

import httpx

from .behaviour_retrieval import CONFIG, ROOT, Model, b, checks, save


def run(model):
    settings = b.read(CONFIG)
    run = b.read(ROOT/'challenge.json')
    sample = b.read(b.SAMPLE/'sample.json')
    rows = {t+'-'+m:r for t,m,r in b.cells(sample,settings['topics'])}
    if any(b.digest(r)!=run['cells'][k]['fingerprint'] for k,r in rows.items()):
        raise ValueError('Control sample changed')
    results = []
    for key,expected,kind,claim,description in b.read(Path('config/coverage/verification-controls.json')):
        cell,index = key.split('/')
        entry = run['cells'][cell]['entries'][index]
        refs = entry['accepted'] or entry['seed']
        seed = dict(kind=kind,evidence=refs['evidence'])
        decision = checks.assess(model,rows[cell],seed,claim,[],context=True)
        results.append(dict(key=key,kind=kind,claim=claim,test=description,expected=expected,
                            passed=bool(decision['accepted']),reason=decision['stop'],
                            urls=[r['url'] for r in refs['evidence']]))
        print(description,expected,results[-1]['passed'],flush=True)
    return dict(results=results,usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Permit paid Luna cache misses')
    args = parser.parse_args()
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        model = Model(client,ROOT/'calls',args.live,reuse=b.ROOT/'calls')
        result = run(model)
        save(ROOT/'controls.json',result)
        print(result['usage'])
