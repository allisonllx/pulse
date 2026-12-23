"""Offline by default. No live collection path. Compare both pipelines on the frozen banks."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from . import observable_facts, observable_audit, observable_patterns, observable_ideas
from .observable_facts import ROOT, TOPICS, b, save, collect
from .interpret_comparison_report import usage, sol


def costs():
    result = {}
    for name in ('facts','audit','patterns','drafts','judges','generation'):
        rate = sol.price if name=='generation' else sol.luna.price
        totals = Counter()
        for folder in (ROOT/name, *(ROOT/t/name for t in TOPICS)):
            totals.update(usage(folder, rate))
        result[name] = dict(requests=totals['requests'], estimatedUSD=round(totals['estimatedUSD'],10),
                            apiSeconds=round(totals['apiSeconds'],3))
    return result


def observations(bank, facts):
    out = {}
    for i,x in facts.items():
        p = bank[x['key']]
        if not 0 <= x['start'] < x['end'] <= len(p['text']):
            raise ValueError('Invalid source position')
        out[i] = dict(summary=x['fact'], source=p['url'], segment=p['segment'], passage=p['passage'],
                      supplement=p['supplement'], accountResolved=bool(p['account']),
                      basis=x['location'], market=p['market'] if x['location']!='unknown' else None,
                      start=p['start']+x['start'], end=p['start']+x['end'])
    return out


def contrast_review(groups, lead, facts):
    if not lead or lead['scope'] != 'market-linked' or lead['review']['counterexamples']:
        return False
    left,right = lead['ids']
    if not facts[left]['market'] or not facts[right]['market'] or facts[left]['market']==facts[right]['market']:
        return False
    return all(any(i in g['members'] and g['scope']==facts[i]['market'] and len(g['members'])>=2
                   for g in groups) for i in (left,right))


def summarize(t, bank, obs, audit, discovery, ideas):
    facts = observations(bank,audit['facts'])
    patterns = discovery['groups']
    lead = discovery['lead']
    sources = {i:bank[row['key']] for i,row in audit['facts'].items()}
    local_pairs = sum(bool(facts[i]['market']) and facts[i]['market']==facts[j]['market']
                      and observable_patterns.independent(sources[i],sources[j])
                      for i,j in combinations(facts,2))
    counts = dict(units=len(bank), screened=obs['screened'], proposed=obs['proposed'],
                  firstCheck=len(obs['facts']), batchAudit=audit['before'],
                  individualAudit=audit['strictCount'], repaired=len(audit['recovered']),
                  informative=audit['beforeDedup'], observations=len(facts),
                  original=sum(not x['supplement'] for x in facts.values()),
                  located=sum(bool(x['market']) for x in facts.values()),
                  accountResolved=sum(x['accountResolved'] for x in facts.values()),
                  threads=len({collect.thread(x['source']) for x in facts.values()}),
                  localPairs=local_pairs, patterns=len(patterns), leads=int(bool(lead)), escalations=int('sol' in ideas),
                  retained=int('interpretation' in ideas), previous=len(ideas['previous']),
                  previousRegraded=sum(x['tier']!='withheld' for x in ideas['previous']),
                  contrastCandidates=int(contrast_review(patterns,lead,facts)))
    return dict(topic=t, bankFingerprint=obs['fingerprint'],counts=counts,observations=facts,
                patterns=patterns,lead=lead, **ideas)


def run(luna=False, allow_sol=False):
    banks, obs = observable_facts.run(luna)
    checked = observable_audit.run(banks,obs,luna)
    patterns = observable_patterns.run(banks,checked,luna)
    results = observable_ideas.run(banks,checked,patterns,luna,allow_sol)
    topics = [summarize(t,banks[t],obs[t],checked[t],patterns[t],results[t]) for t in TOPICS]
    counts = Counter()
    for topic in topics:
        counts.update(topic['counts'])
    ledger = costs()
    report = dict(scope='Model-checked self-reports. Interpretations are hypotheses. Market links do not establish residence.',
                  counts=counts, topics=topics, experimentCosts=ledger,
                  estimatedUSD=round(sum(v['estimatedUSD'] for v in ledger.values()),10))
    save(ROOT/'comparison.json',report)
    print(dict(counts), ledger, report['estimatedUSD'])
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live-luna',action='store_true',help='Allow billable Luna cache misses')
    parser.add_argument('--live-sol',action='store_true',help='Allow selected billable Sol cache misses')
    parser.add_argument('--export',action='store_true',help='Update the shareable JSON report')
    args = parser.parse_args()
    result = run(args.live_luna,args.live_sol)
    if args.export:
        Path('docs/observable-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
