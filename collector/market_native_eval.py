"""Paired comparison of native tool calling and the JSON-planned ReAct follow-up."""
import argparse
import hashlib
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from . import market_react_eval as rubric
from .market_native import OUTPUT, ROOT, TOPICS, b, luna, react, save

REFERENCE = Path('docs/market-react-results.json')


def pair(lead):
    return frozenset(b.url_key(lead[k]['url']) for k in ('left','right'))


def retrieval_tools(turn,bank,lead):
    """List every action that returned this pair, without inferring causal credit."""
    ps = bank['passages']
    def matches(key,side):
        p = ps[key]
        return (p['url'],p['passage'])==(lead[side]['url'],lead[side]['passage'])
    return sorted({g['name'] for g in turn['results'] if matches(g['anchor'],'left')
                   and any(matches(k,'right') for k in g['ids'])})


def audit(row,client,live):
    t = row['topic']
    bank = b.read(ROOT/t/'search.json')
    trace = b.read(OUTPUT/t/'trace.json')
    if trace['fingerprint']!=row['fingerprint'] or b.digest(bank)!=row['fingerprint']:
        raise ValueError('Unmatched evidence')
    model = b.Model(client,OUTPUT/t/'calls',live,reuse=react.OUTPUT/t/'calls')
    leads = trace['leads']
    old = [x for x in row['leads'] if x['round']]
    seen = {pair(x) for x in row['leads'] if not x['round']}
    for lead in leads:
        urls = pair(lead)
        if len(urls)!=2 or urls in seen or lead['left']['market']==lead['right']['market']:
            raise ValueError('Invalid pair')
        seen.add(urls)
        lead['retrievedBy']=retrieval_tools(trace['history'][lead['round']-1],bank,lead)
        if not lead['retrievedBy']:
            raise ValueError('Missing tool provenance')
        lead['assessment']=rubric.rate(model,rubric.blind(lead,bank))
        lead['alsoInReact']=any(urls==pair(x) for x in old)
    rounds = []
    for turn in trace['history']:
        rounds.append(dict(tools=dict(Counter(x['name'] for x in turn['results'])),
                           skipped=turn['skipped'],
                           outcomes=dict(Counter(x['reason'] for x in turn['outcomes']))))
    return dict(topic=t,fingerprint=row['fingerprint'],baseline=len(row['leads'])-len(old),
                reactAdded=len(old),nativeAdded=len(leads),rounds=rounds,leads=leads)


def costs():
    calls = [b.read(p) for t in TOPICS for p in (OUTPUT/t/'calls').glob('*.json')]
    def totals(items):
        return dict(calls=len(items),estimatedUSD=sum(luna.price(c['usage']) for c in items)/1e8,
                    apiSeconds=round(sum(c['seconds'] for c in items),3))
    return {k:totals([c for c in calls if (c['stage']=='editorial')==flag])
            for k,flag in [('discovery',False),('assessment',True)]}


def run(live=False):
    rubric.check_protocol()
    for line in Path('config/coverage/market-native.sha256').read_text().splitlines():
        expected,path = line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('Changed benchmark dependency: '+path)
    reference = b.read(REFERENCE)
    if tuple(x['topic'] for x in reference['topics'])!=TOPICS:
        raise ValueError('Missing reference topics')
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        topics = list(pool.map(lambda row:audit(row,client,live),reference['topics']))
    base = [x for t in reference['topics'] for x in t['leads'] if not x['round']]
    added = [x for t in topics for x in t['leads']]
    calls = sum((Counter(r['tools']) for t in topics for r in t['rounds']),Counter())
    outcomes = sum((Counter(r['outcomes']) for t in topics for r in t['rounds']),Counter())
    summary = dict(react=reference['summary']['added'],native=rubric.stats(added),
                   combined=rubric.stats(base+added),sharedPairs=sum(x['alsoInReact'] for x in added),
                   tools=dict(calls),outcomes=dict(outcomes),incremental=costs())
    save(OUTPUT/'summary.json',dict(model=reference['model'],scope=reference['scope'],
                                   summary=summary,topics=topics))
    print(summary)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow billable Luna ratings')
    run(parser.parse_args().live)
