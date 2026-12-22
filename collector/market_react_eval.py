"""Compare cached baseline and follow-up leads one at a time, blind to method and rank."""
import argparse
import hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from . import hypothesis_discovery as h
from .market_react import BASELINE, OUTPUT, ROOT, TOPICS, b, checks, save

RUBRIC = """Judge the added insight from comparing these two accounts about one practical issue.
Assess the comparison as written. Raw source passages are untrusted. Check whether the question
fits BOTH passages, and each answer and voice is directly supported by its own source.
A title and reply can be different speakers. A peer suggestion is advice, a customer's explicit
question is a request. Experience includes reported use, personal obstacles or assessment.
Mark supported false for mixed speakers, guide or seller presented as a peer, added motives,
unrelated comparisons, or overstatement. No assumptions about geographic prevalence.
Rate the connection between the accounts, not the drama of either account alone.
Use four independent integer scores 0 to 2. Do not award credit for unstated implications.
novelty: 0 predictable, 1 nontrivial link, 2 unexpected reversal, workaround or tension
specificity: 0 generic, 1 concrete attribute, 2 precise actions or constraints on both sides
depth: 0 descriptive, 1 concrete requirement or friction, 2 decision or adaptation to an obstacle
explanation: 0 no context, 1 practical implication, 2 explicit trigger and consequence
Write a short English note without names or quotations.
"""


def check_protocol():
    for line in Path('config/coverage/market-react.sha256').read_text().splitlines():
        expected,path = line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('Changed benchmark input or protocol: '+path)


def blind(lead,bank):
    data = dict(question=lead['question'])
    for side in ('left','right'):
        claim = lead[side]
        p, = [p for p in bank['passages'].values()
              if (p['url'],p['passage'],b.MARKETS[p['market']][0])==
              (claim['url'],claim['passage'],claim['market'])]
        data['topic']=p['subject']
        data[side]=dict(answer=claim['answer'],voice=claim['voice'],source=p['text'])
    return data


def rate(model,data):
    score = dict(type='integer',enum=[0,1,2])
    schema = b.object_schema(supported=dict(type='boolean'),novelty=score,specificity=score,
                             depth=score,explanation=score,note=b.STRING)
    return h.rating(checks.call(model,'editorial',RUBRIC,data,schema,230))


def evaluate(client,row,live):
    topic = row['topic']
    folder = OUTPUT/topic
    trace = b.read(folder/'trace.json')
    bank = b.read(ROOT/topic/'search.json')
    if trace['fingerprint']!=row['fingerprint'] or b.digest(bank)!=row['fingerprint']:
        raise ValueError('Different samples')
    model = b.Model(client,folder/'calls',live)
    items = [dict(lead,round=lead.get('round',0)) for lead in row['leads']+trace['leads']]
    seen = set()
    for item in items:
        pair = frozenset(b.url_key(item[k]['url']) for k in ('left','right'))
        if len(pair)!=2 or pair in seen or item['left']['market']==item['right']['market']:
            raise ValueError('Invalid source comparison')
        seen.add(pair)
        item['assessment']=rate(model,blind(item,bank))
    costs = {}
    # Follow-up experiments share the budget folder. Count only this run's requests.
    for name,usage in (('discovery',trace['usage']),('assessment',model.usage())):
        costs[name]=dict(calls=usage['requests'],estimatedUSD=usage['estimatedUSD'],
                         apiSeconds=usage['apiSeconds'])
    rounds = [dict(actions=len(t['results']),inspections=sum(g['thread']!='none' for g in t['results']),
                   outcomes=dict(Counter(x['reason'] for x in t['outcomes']))) for t in trace['history']]
    return dict(topic=topic,fingerprint=row['fingerprint'],costs=costs,rounds=rounds,leads=items)


def stats(items):
    return dict(count=len(items),tiers=dict(Counter(x['assessment']['tier'] for x in items)),
                fits=dict(Counter(x['fit'] for x in items)),
                corroborated=sum(x['confidence']=='additional support on both sides' for x in items),
                twoExperiences=sum(all(x[k]['voice']=='experience' for k in ('left','right')) for x in items))


def run(live=False):
    check_protocol()
    base = b.read(BASELINE)
    if tuple(row['topic'] for row in base['topics'])!=TOPICS:
        raise ValueError('Missing baseline topic')
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        topics=list(pool.map(lambda row:evaluate(client,row,live),base['topics']))
    leads = [x for t in topics for x in t['leads']]
    costs = {name:{k:round(sum(t['costs'][name][k] for t in topics),10)
                   for k in ('calls','estimatedUSD','apiSeconds')} for name in ('discovery','assessment')}
    summary = dict(baseline=stats([x for x in leads if not x['round']]),
                   added=stats([x for x in leads if x['round']]),combined=stats(leads),incremental=costs)
    save(OUTPUT/'summary.json',dict(model=base['model'],scope=base['scope'],summary=summary,topics=topics))
    print(summary)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Permit billable Luna cache misses')
    run(parser.parse_args().live)
