"""Reuse the earlier individual observation generator to recover distinctive single replies."""
import argparse
import httpx

from . import hypothesis_discovery as h
from . import market_seeds as ms
from .market_seeds import b, ROOT, TOPICS, checks, save

ISSUE = """Identify the specific practical question raised by each customer account.
Use neutral English search phrases that could find different ways of addressing that issue.
Avoid inferred motivation, location, brand, price and the particular solution. Do not add facts.
"""


def extend(model,topic,bank):
    sample = b.read(b.SAMPLE/'sample.json')
    proposed = {}
    for _,m,rows in b.cells(sample,[topic]):
        for seed in h.generate(model,rows):
            key = m+seed['key']
            if key in bank['anchors']:
                continue
            p = bank['passages'][key]
            proposed[key] = dict(p,key=key,kind=seed['kind'],fact=seed['fact'])
    if not proposed:
        return {}
    schema = b.object_schema(**{k:b.STRING for k in proposed})
    data = {k:p['fact'] for k,p in proposed.items()}
    issues = checks.call(model,'group',ISSUE,data,schema,600)
    for k,p in proposed.items():
        p['need'] = issues[k]
    subject = next(iter(proposed.values()))['subject']
    checked = ms.validate(model,subject,list(proposed.values()))
    return {p['key']:p for p in checked}


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=TOPICS)
    parser.add_argument('--live',action='store_true')
    args = parser.parse_args()
    folder = ROOT/args.topic
    bank = b.read(folder/'search.json')
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        model = b.Model(client,folder/'calls',args.live,reuse=h.ROOT/args.topic/'calls')
        result = extend(model,args.topic,bank)
    save(folder/'extended.json',dict(fingerprint=b.digest(bank),checked=result,usage=model.usage()))
    print(len(result),sum(v['verdict']=='support' for v in result.values()),model.usage())
