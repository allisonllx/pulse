"""Summarize the paired trial without copying private passages or verification quotes."""
from collections import Counter

from . import interpret_compare as trial
from .interpret_compare import sol, original, report, b, save


def usage(folder,cost):
    records=[b.read(p) for p in folder.glob('*.json')]
    return dict(requests=len(records),estimatedUSD=sum(cost(c['usage']) for c in records)/1e8,
                apiSeconds=round(sum(c['seconds'] for c in records),3),
                reasoningTokens=sum(c['usage']['output_tokens_details']['reasoning_tokens'] for c in records))


def brief(item,bank):
    result=report.safe_export(bank,item)
    result.pop('votes',None)
    result.update(action=item['action'],assessment=item['assessment'])
    # Keep rejected questions available for audit without presenting them as findings.
    if 'question' not in result:
        result['auditOnlyQuestion']=item['draft']['question']
    return result


def topic(t,state):
    left=state['control']
    ratings=b.read(original.OUTPUT/t/'rank.json')
    if b.digest(left)!=ratings['fingerprint']:
        raise ValueError('Stale Luna ratings')
    right=b.read(sol.ROOT/t/'verified.json')
    duels=b.read(sol.ROOT/t/'duels.json')
    questions=b.read(sol.ROOT/t/'questions.json')
    by_id={x['id']:x for x in questions['items']}
    if any(x['fingerprint']!=b.digest(state['jobs']) for x in (right,duels,questions)):
        raise ValueError('Stale trial')
    cases=[]
    for a,grade,c,duel in zip(left,ratings['items'],right['jobs'],duels['comparisons'],strict=True):
        if not (a['id']==grade['id']==c['id']==duel['id']):
            raise ValueError('Mismatched case')
        old=dict(a,action=grade['action'],assessment=grade['vote'])
        result=trial.verdict(duel['votes'],a,c)
        cases.append(dict(id=a['id'],scope=a['scope'],winner=result,ballots=duel['votes'],
                          questions=by_id[a['id']] if a['scope']=='matched' else None,
                          luna=brief(old,state['split']),sol=brief(c,state['split'])))
    return dict(topic=t,fingerprint=b.digest(state['split']),cases=cases)


def summarize(cases):
    stats=dict(n=len(cases),results=dict(Counter(c['winner'] for c in cases)))
    stats['questionsOnly']=dict(Counter(c['questions']['winner'] for c in cases if c['questions']))
    for model in ('luna','sol'):
        stats[model]=dict(actions=dict(Counter(c[model]['action'] for c in cases)),
                          confirmedMatches=sum(c[model]['directMatches'] for c in cases),
                          consistentNovelty=sum(all(v[model]['novelty']>v['luna' if model=='sol' else 'sol']['novelty']
                                                    for v in c['ballots']) for c in cases),
                          questionResults=dict(Counter(c[model]['outcome'] for c in cases if 'outcome' in c[model])))
    return stats


def run():
    states=trial.load()
    topics=[topic(t,s) for t,s in states.items()]
    costs={k:usage(sol.ROOT/k,sol.price if k=='generation' else sol.luna.price)
           for k in ('generation','duels','verification')}
    comparison=dict(sol=sol.MODEL,luna=sol.luna.Luna.model,incremental=costs,
                    cachedLunaGeneration={k:round(sum(s['usage'][k] for s in states.values()),10)
                                          for k in ('requests','estimatedUSD','apiSeconds')},
                    estimatedUSD=round(sum(x['estimatedUSD'] for x in costs.values()),10))
    for key in ('matched','research only'):
        comparison[key]=summarize([c for t in topics for c in t['cases'] if c['scope']==key])
    print(comparison)
    save(sol.ROOT/'comparison.json',dict(summary=comparison,topics=topics,
         scope='Research hypotheses only. A preference vote does not imply adoption or factual corroboration.'))


if __name__=='__main__':
    run()
