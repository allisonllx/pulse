"""Compare the frozen observation corpus with behaviour-targeted Monid additions."""
import argparse
from collections import Counter
import json
from pathlib import Path

from . import behaviour_collect, behaviour_recovery, behaviour_expand, behaviour_passages, behaviour_interpret
from .behaviour_search import ROOT, TOPICS, b, save, REFERENCE
from .interpret_comparison_report import usage, sol


def ledger():
    costs = {}
    for name in ('planning','recovery','facts','patterns','passages','drafts','judges','generation'):
        totals = Counter()
        for folder in (ROOT/name,*(ROOT/t/name for t in TOPICS)):
            totals.update(usage(folder,sol.price if name=='generation' else sol.luna.price))
        costs[name] = dict(requests=totals['requests'],estimatedUSD=round(totals['estimatedUSD'],10),
                           apiSeconds=round(totals['apiSeconds'],3))
    return costs


def count(result, checks, ideas, previous):
    rows = result['observations']
    new = {i:x for i,x in rows.items() if i.startswith('n')}
    return dict(observations=len(rows),new=len(new),located=sum(bool(x['market']) for x in rows.values()),
        resolved=sum(x['accountResolved'] for x in rows.values()),
        pairs=checks['pairsAfter']['eligible'],patterns=len(result['groups']),
        pairedPatterns=len(checks['pairsAfter']['matches']),seedMatches=len(result['matched']),
        retained=int(bool(ideas['previous']))+int('added' in ideas),
        newInterpretations=int('added' in ideas),sol=int('sol' in ideas),
        contrastCandidates=int(behaviour_expand.benchmark.contrast_review(
            result['groups'], result['lead'], rows)),
        priorPatterns=len(previous['patterns']))


def aggregate(rows):
    counts = Counter()
    for row in rows:
        counts.update(row)
    return dict(counts)


def run(monid=False,luna=False,allow_sol=False):
    baseline = {r['topic']:r for r in b.read(REFERENCE)['topics']}
    banks, initial = behaviour_collect.run(monid,luna)
    first = behaviour_expand.run(banks,initial,luna)
    recovered = behaviour_recovery.run(banks,initial,luna,monid)
    final = behaviour_expand.run(banks,recovered,luna)
    checks = behaviour_passages.run(final,luna)
    ideas = behaviour_interpret.run(final,luna,allow_sol)
    topics = {}
    for t in TOPICS:
        result = final[t][2]
        if checks[t]['pairsBefore']['eligible'] != baseline[t]['counts']['localPairs']:
            raise ValueError('Different comparison pool')
        topics[t] = dict(plan=initial['plans'][t],control=baseline[t]['counts'],
            initial=dict(collection=initial['stats'][t],stats=first[t][2]['stats'],
                         patterns=first[t][2]['groups'],matched=first[t][2]['matched']),
            collection=recovered['stats'][t],analysis=result,passageCheck=checks[t],ideas=ideas[t],
            counts=count(result,checks[t],ideas[t],baseline[t]))
    costs = ledger()
    timing = ROOT/'timing.json'
    output = dict(scope='Existing observations fixed. Additions and exploratory diagnostics on the same six topics.',
        baseline=str(REFERENCE),topics=topics,control=aggregate(x['control'] for x in topics.values()),
        firstCollection=aggregate(initial['stats'].values()),firstAudit=aggregate(x[2]['stats'] for x in first.values()),
        collection=aggregate(recovered['stats'].values()),audit=aggregate(x[2]['stats'] for x in final.values()),
        totals=aggregate(x['counts'] for x in topics.values()),experimentCosts=costs,
        estimatedUSD=round(sum(c['estimatedUSD'] for c in costs.values()),10),
        monidRuns=b.read(timing) if timing.exists() else [])
    save(ROOT/'comparison.json',output)
    print(output['totals'],output['estimatedUSD'])
    return output


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-monid',action='store_true',help='Permit price-checked free endpoint misses')
    parser.add_argument('--live-luna',action='store_true',help='Permit billable Luna cache misses')
    parser.add_argument('--live-sol',action='store_true',help='Permit selected billable Sol cache misses')
    parser.add_argument('--export',action='store_true',help='Refresh the shareable report')
    args = parser.parse_args()
    report = run(args.live_monid,args.live_luna,args.live_sol)
    if args.export:
        Path('docs/behaviour-collection-results.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
