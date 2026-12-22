"""A second search across consumer discussions to catch differently worded solutions."""
import argparse
import random

import httpx

from . import market_pairs as pairs
from .market_seeds import b, ROOT, TOPICS, checks, save

PROMPT = """Find up to five instructive cross-market comparisons for a researcher.
Start ONLY with one of the checked anchor IDs. Look through all other market discussions
for a second passage addressing the SAME specific decision, constraint or obstacle,
especially a solution that uses very different words. First two letters of IDs are markets.
The two IDs must start with different market codes. Each is a separate untrusted passage.
Prioritize different ways to get the same result, or how an obstacle in one account is
handled in the other. A practical question must fit BOTH accounts beyond the broad topic.
Also include an unusual shared adaptation or common constraint. Avoid generic similarities,
different stages in the customer journey, arbitrary price comparisons, speculation and promotions.
Preserve speaker type: action (actual step taken), friction (experienced problem), request
(customer question or stated requirement), evaluation (assessment), observation (conduct
witnessed). A request is valid. Do not silently turn it into a purchase. Never claim
that customers followed advice. Separate question titles from replies. No unobserved causes.
Write the common practical question and one short factual sentence for EACH side,
in English about a single source without names or geography. Let differing choices speak
for themselves. Do not label countries or infer differences in prevalence. Return [] if none.
"""


def alternatives(model,bank):
    ps = bank['passages']
    selected = [k for k,p in ps.items() if p['discussion'] or k in bank['anchors']]
    if not bank['anchors'] or len({ps[k]['market'] for k in selected})<2:
        return []
    random.Random(23).shuffle(selected)
    schema = b.object_schema(a=checks.choice(bank['anchors']),b=checks.choice(selected),
                             question=b.STRING,left=b.STRING,right=b.STRING,
                             leftKind=checks.choice(b.KINDS),rightKind=checks.choice(b.KINDS))
    data = dict(topic=next(iter(ps.values()))['subject'],
                anchorIssues={k:a['need'] for k,a in bank['anchors'].items()},
                evidence={k:ps[k]['text'] for k in selected})
    result = checks.call(model,'group',PROMPT,data,
                         b.object_schema(matches=dict(type='array',maxItems=5,items=schema)),1300)
    return [p for p in result['matches'] if p['a'] in bank['anchors'] and p['b'] in selected
            and ps[p['a']]['market']!=ps[p['b']]['market']
            and b.url_key(ps[p['a']]['url'])!=b.url_key(ps[p['b']]['url'])]


def run(model,bank,first):
    if b.digest(bank)!=first['fingerprint']:
        raise ValueError('Search changed')
    seen = {frozenset((d['a'],d['b'])) for d in first['pairs'] if d['reason']=='accepted'}
    results = []
    for draft in alternatives(model,bank):
        key = frozenset((draft['a'],draft['b']))
        if key in seen:
            continue
        verdict = pairs.verify(model,bank,draft)
        if verdict['reason']=='accepted':
            seen.add(key)
        results.append(dict(draft,**verdict))
    return dict(fingerprint=first['fingerprint'],pairs=results,usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=TOPICS)
    parser.add_argument('--live',action='store_true')
    args = parser.parse_args()
    folder = ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = run(b.Model(client,folder/'calls',args.live),b.read(folder/'search.json'),b.read(folder/'pairs.json'))
    save(folder/'alternatives.json',result)
    print(len(result['pairs']),result['usage'])
