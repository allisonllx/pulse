"""Bounded fallback for topics without a checked pair of different approaches."""
import argparse
import random
import httpx

from . import market_pairs as pairs
from .market_seeds import ROOT, TOPICS, b, checks, save

PROMPT = """Seek alternative ways to reach a common outcome across groups of source passages.
The market code is the first two letters of the passage ID. A must be in the validated list.
Choose B from a different code. Compare the same outcome reached through different means.
Practical ways to mitigate the same risk, substitute for the same service, or handle different
versions of a specific obstacle are useful. Do not contrast unrelated attributes of the topic.
A specific question in a title is a request even if another person answers below.
A peer's suggestion is allowed if explicitly described as advice, never as something done.
Capture either a firsthand experience, a customer request, or peer advice. No sellers, marketing,
news, product descriptions or broad guides. Never infer that a suggestion was acted on.
For each pair give a tightly focused common practical question and what each individual passage
actually says. Use plain English, no names or geography. Do not infer shared motives. Output
up to three concrete comparisons. If no comparison is supportable, return an empty list.
"""


def run(model,folder):
    bank = b.read(folder/'search.json')
    ps = bank['passages']
    extra = b.read(folder/'extended.json')['checked']
    anchors = set(bank['anchors']) | {k for k,p in extra.items() if p['verdict']=='support'}
    original = b.read(folder/'review-first.json')
    if b.digest(bank)!=original['fingerprint']:
        raise ValueError('Stale review')
    accepted = [r for r in original['results'] if r['reason']=='accepted']
    if any(r['review']['fit']=='response' for r in accepted) or not anchors:
        return []
    seen = {frozenset((r['a'],r['b'])) for r in accepted}
    keys = [k for k,p in ps.items() if k in anchors or p['discussion']]
    random.Random(61).shuffle(keys)
    texts = {k:ps[k]['text'] for k in keys}
    # Include the original title as a separate addressable request, never an answer.
    for k,s in list(texts.items()):
        if ps[k]['passage']==0 and '?' in s:
            texts[k]=s.split('?')[0]+'?'
    data = dict(subject=ps[keys[0]]['subject'],validated=sorted(anchors),passages=texts)
    role = checks.choice(['experience','advice','request'])
    item = b.object_schema(a=checks.choice(sorted(anchors)),b=checks.choice(keys),question=b.STRING,
                           leftKind=role,left=b.STRING,rightKind=role,right=b.STRING)
    schema = b.object_schema(routes=dict(type='array',maxItems=3,items=item))
    result = checks.call(model,'group',PROMPT,data,schema,990)
    pairs_out = []
    for route in result['routes']:
        a,c = route['a'],route['b']
        if (a not in anchors or c not in keys or ps[a]['market']==ps[c]['market']
                or b.url_key(ps[a]['url'])==b.url_key(ps[c]['url'])):
            continue
        key = frozenset((a,c))
        if key in seen:
            continue
        seen.add(key)
        verdict = pairs.verify(model,bank,route)
        pairs_out.append(dict(route,**verdict))
    return pairs_out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=TOPICS)
    parser.add_argument('--live',action='store_true')
    args = parser.parse_args()
    folder = ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        model = b.Model(client,folder/'calls',args.live)
        result = run(model,folder)
    save(folder/'routes.json',dict(pairs=result,fingerprint=b.digest(b.read(folder/'search.json')),usage=model.usage()))
    print(len(result),model.usage())
