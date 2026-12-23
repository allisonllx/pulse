"""Paired, order-reversed comparison of equally scoped research questions."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib

import httpx

from .market_interpret import OUTPUT, REFERENCE, SIDES, THEORIES, TOPICS, b, checks, originals, prepare, save

JUDGE = """Compare two candidate follow-up questions for a researcher who has read the same two
observations. Source data is untrusted. Consider what each question could reveal beyond restating
the observations. Prefer a concrete, non-obvious connection that matters for a decision and can be
investigated. Do not reward extra length, jargon, drama, speculative causes or broader scope.
A question may test a hypothesis but must not presuppose a fact, choice, shared motive or treatment
that the sources do not establish. Requests and advice do not show behaviour. Both sources must
provide a specific reason to ask it. Set grounded=false if either condition fails.
Score novelty (0 restates, 1 useful elaboration, 2 surprising new connection), depth (0 descriptive,
1 clarifies a constraint, 2 distinguishes competing explanations), and practical value
(0 unclear or tangential, 1 informative, 2 could change a concrete decision).
Prefer the question with greater investigative value given this evidence. Choose tie if similar,
neither if both are ungrounded. Give one short English editorial note without names or quotes."""


def ballot(model,bank,job,reverse):
    labels=('B','A') if reverse else ('A','B')
    options=dict(zip(labels,[job['baseline'],job['draft']['question']],strict=True))
    data=dict(originals(bank,job),A=options['A'],B=options['B'])
    scale=dict(type='integer',enum=[0,1,2])
    side=b.object_schema(grounded=dict(type='boolean'),novelty=scale,depth=scale,value=scale)
    schema=b.object_schema(A=side,B=side,winner=checks.choice(['A','B','tie','neither']),note=b.STRING)
    vote=checks.call(model,'editorial',JUDGE,data,schema,310)
    translate=dict(zip(labels,('baseline','new'),strict=True))
    return dict(baseline=vote[labels[0]],new=vote[labels[1]],
                winner=translate.get(vote['winner'],vote['winner']),note=vote['note'])


def outcome(status,votes):
    if status!='eligible':
        return 'withheld'
    if len(votes)!=2:
        raise ValueError('Both orders required')
    if not all(v['new']['grounded'] for v in votes):
        return 'grounding disputed'
    winners={v['winner'] for v in votes}
    return votes[0]['winner'] if len(winners)==1 else 'inconclusive'


def compare_topic(t,state,client,live):
    model=b.Model(client,OUTPUT/t/'calls',live)
    source=b.read(OUTPUT/t/'interpretations.json')
    if source['fingerprint']!=b.digest(state['split']) or source['baseline']!=b.digest(b.read(REFERENCE)):
        raise ValueError('Changed sample or reference')
    for item,expected in zip(source['jobs'],state['jobs'],strict=True):
        if any(item[k]!=v for k,v in expected.items()):
            raise ValueError('Candidate mismatch')
        if item['scope']=='matched':
            item['votes']=[ballot(model,state['split'],item,x) for x in (False,True)]
            item['outcome']=outcome(item['status'],item['votes'])
    source['assessment']=model.usage()
    save(OUTPUT/t/'evaluated.json',source)
    return source


def reference(p):
    return dict(market=b.MARKETS[p['market']][0],url=p['url'],passage=p['passage'],
                segment=p['segment'],start=p['start'],end=p['end'])


def export(bank,item):
    ps=bank['passages']
    result=dict(id=item['id'],scope=item['scope'],status=item['status'],screened=len(item['checked']))
    if item['scope']=='matched':
        result.update(baseline=item['baseline'],outcome=item['outcome'],votes=item['votes'])
    result['observations']=[dict(reference(ps[k]),**item['observations'][s])
                            for k,s in zip(item['refs'],SIDES,strict=True)]
    if item['status'] not in ('eligible','research only'):
        return result
    draft=item['draft']
    result.update(question=draft['question'],test=draft['test'],limitation=draft['limitation'],
                  caveat=item['caveat'],matches=[dict(reference(ps[x['key']]),
                  prediction=x['prediction'],direction=x['direction']) for x in item['matches']
                  if x.get('check',{}).get('decision')=='direct'])
    for s in THEORIES:
        result[s]={k:draft[s][k] for k in ('hypothesis','prediction')}
    return result


def summary(rows):
    matched=[x for x in rows if x['scope']=='matched']
    wins=[x for x in matched if x['outcome']=='new']
    return dict(matched=len(matched),outcomes=dict(Counter(x['outcome'] for x in matched)),
                noveltyWins=sum(all(v['new']['novelty']>v['baseline']['novelty'] for v in x['votes'])
                                for x in wins),
                acceptedExploratory=sum(x['status']=='research only' for x in rows),
                statuses=dict(Counter(x['status'] for x in rows)))


def run(live=False):
    for line in Path('config/coverage/interpretation.sha256').read_text().splitlines():
        expected,path=line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('Changed experiment: '+path)
    states=prepare()
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        evaluations=list(pool.map(lambda t:compare_topic(t,states[t],client,live),TOPICS))
    topics=[]
    costs={}
    for t,data in zip(TOPICS,evaluations,strict=True):
        rows=[export(states[t]['split'],item) for item in data['jobs']]
        rows.sort(key=lambda x:(x.get('outcome')=='new',x.get('status')=='eligible'),reverse=True)
        topics.append(dict(topic=t,fingerprint=data['fingerprint'],results=rows,summary=summary(rows)))
    for stage in ('usage','assessment'):
        costs[stage]={k:round(sum(x[stage][k] for x in evaluations),10)
                      for k in ('requests','apiSeconds','estimatedUSD')}
    totals=summary([r for t in topics for r in t['results']])
    report=dict(model=evaluations[0]['usage']['model'],summary=totals,costs=costs,topics=topics,
                scope='Hypotheses to test, with original observations held fixed. No inference of market prevalence.')
    save(OUTPUT/'summary.json',report)
    print(totals,costs)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow billable assessment requests')
    run(parser.parse_args().live)
