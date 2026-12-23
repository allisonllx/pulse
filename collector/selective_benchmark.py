"""Replay frozen controls, selective escalation and independent Monid evidence checks."""
import argparse
from collections import Counter

import httpx

from . import hypothesis_collect as collect, hypothesis_verify as verify, hypothesis_independence as identity
from . import selective_interpret as route
from .interpret_comparison_report import usage
from .monid import Monid
from .selective_interpret import TOPICS, ROOT, KEPT, b, sol, save


def counts(jobs):
    matched = [j for j in jobs if j['scope'] == 'matched']
    return dict(pairs=len(matched), retained=sum(j['action'] in KEPT for j in matched),
                standout=sum(j['action'] == 'standout hypothesis' for j in matched),
                direct=sum(not route.missing(j) for j in matched))


def summarize(state, plan):
    before, after = state['control'], state['hybrid']
    candidate = state.get('candidate')
    summary = dict(luna=counts(before), selective=counts(after), escalated=None, probe=None)
    if candidate:
        summary['escalated'] = dict(id=candidate['id'], action=candidate['action'],
                                    outcome=candidate['outcome'], grade=candidate['assessment'],
                                    before=state['selected']['draft']['question'],
                                    proposed=candidate['draft']['question'])
    if plan:
        job = next(j for j in after if j['id'] == plan['id'])
        ps = state['split']['passages']
        summary['probe'] = dict(id=plan['id'], model=plan['model'], scope=plan['scope'],
                                retained=plan['retained'], question=plan['draft']['question'],
                                predictions={k:plan['draft'][k]['prediction'] for k in route.first.THEORIES},
                                sources=[dict(market=ps[k]['market'], url=ps[k]['url']) for k in job['refs']])
    return summary


def sol_usage(states):
    drafts = [s['candidate']['draft'] for s in states.values() if s.get('candidate')]
    records = [b.read(p) for folder in (sol.ROOT, ROOT) for p in (folder/'generation').glob('*.json')]
    selected = [next(r for r in records if r.get('output') == draft) for draft in drafts]
    return dict(requests=len(selected), estimatedUSD=sum(sol.price(r['usage']) for r in selected)/1e8,
                apiSeconds=round(sum(r['seconds'] for r in selected), 3))


def totals(topics, arms):
    summary = {}
    for arm in arms:
        stats = Counter()
        for topic in topics.values():
            if arm in topic:
                stats.update(topic[arm]['collection'])
                stats.update(topic[arm]['stats'])
        summary[arm] = dict(stats, direct=stats['direct'])
    summary['contrastsForReview'] = sum(x.get('result') == 'contrast for review' for x in topics.values())
    summary['retainedProbes'] = sum(bool(x['probe'] and x['probe']['retained']) for x in topics.values())
    return summary


def run(*, luna=False, monid=False, allow_sol=False, fallback=True):
    states = route.load()
    with httpx.Client(timeout=90, trust_env=False, follow_redirects=False) as client:
        review = route.escalate(client, states, luna, allow_sol=allow_sol)
        planner = b.Model(client, ROOT/'planning', luna)
        plans = {t:route.plan(planner, s) for t,s in states.items()}
        for t, plan in plans.items():
            save(ROOT/t/'plan.json', plan)
        initial = collect.collect(states, plans, monid)
        arms = {'initial':initial}
        if fallback:
            gaps = collect.fill_gaps(planner, plans, initial)
            arms['fallback'] = collect.collect(states, plans, monid, previous=initial, gaps=gaps)
        verifier = b.Model(client, ROOT/'verification', luna)
        topics = {t:summarize(states[t], plans[t]) for t in TOPICS}
        api = Monid(ROOT/'monid', offline=not monid)
        try:
            for t, plan in plans.items():
                if not plan:
                    continue
                accounts = set()
                matches = []
                for arm, data in arms.items():
                    rows = data[t]['rows']
                    result = verify.audit(verifier, plan, rows)
                    identity.apply(api, states[t], plan, rows, result, accounts)
                    matches.extend(result['matches'])
                    topics[t][arm] = dict(collection=data[t]['stats'], **result)
                topics[t]['result'] = verify.classify(plan, matches)
        finally:
            api.client.close()
    costs = {k:usage(ROOT/k, sol.price if k == 'generation' else sol.luna.price)
             for k in ('planning','generation','review','verification')}
    timing = ROOT/'timing.json'
    out = dict(topics=topics, evidence=totals(topics, arms),
               selectedSol=sol_usage(states), selectedReview=review,
               experimentLedgers=costs, planner=planner.usage(), verifier=verifier.usage(),
               monidCacheEntries=len(list((ROOT/'monid').glob('*.json'))),
               collectionRuns=b.read(timing) if timing.exists() else [])
    for key in ('luna','selective'):
        out[key] = sum((Counter(r[key]) for r in topics.values()), Counter())
        out[key] = {k:out[key][k] for k in next(iter(topics.values()))[key]}
    out['estimatedUSD'] = round(sum(x['estimatedUSD'] for x in costs.values()), 10)
    save(ROOT/('comparison.json' if fallback else 'first-pass.json'), out)
    print(out['luna'], out['selective'], out['estimatedUSD'])
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-luna', action='store_true', help='Allow billable planning and review misses')
    parser.add_argument('--live-sol', action='store_true', help='Allow billable Sol misses for selected drafts')
    parser.add_argument('--live-monid', action='store_true', help='Allow zero-priced searches and comments only')
    parser.add_argument('--no-fallback', action='store_true', help='First collection pass only')
    options = parser.parse_args()
    run(luna=options.live_luna, monid=options.live_monid, allow_sol=options.live_sol,
        fallback=not options.no_fallback)
