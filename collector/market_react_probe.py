"""Two-round control. After round one, inspect other speakers in rejected thread pairs."""
import argparse
from concurrent.futures import ThreadPoolExecutor

import httpx

from . import market_counters, market_react as agent
from .market_react_eval import blind, check_protocol, rate, stats
from .market_react import BASELINE, OUTPUT, b, save


def inspect(state,turn):
    ps = state['bank']['passages']
    groups = []
    for outcome in turn['outcomes']:
        if outcome['reason'] in ('accepted','duplicate','outside search'):
            continue
        a,c = outcome['a'],outcome['b']
        # Either direction is eligible when that side already has a validated start.
        for key,other in ((a,c),(c,a)):
            if key not in state['anchors']:
                continue
            ids = [k for k,p in ps.items() if k!=other and p['market']==ps[other]['market']
                   and b.url_key(p['url'])==b.url_key(ps[other]['url'])]
            if ids:
                groups.append(dict(anchor=key,thread=other,ids=ids[:20],
                                   query=state['anchors'][key]['need'],
                                   rejectedQuestion=outcome['question'],reason=outcome['reason']))
    return groups


def branch(row):
    state = agent.start(row['topic'],row)
    trace = b.read(OUTPUT/row['topic']/'trace.json')
    if trace['fingerprint']!=row['fingerprint']:
        raise ValueError('Different sample')
    first = trace['history'][0] if trace['history'] else dict(results=[],outcomes=[])
    state['leads'] = [x for x in trace['leads'] if x['round']==1]
    for x in state['leads']:
        state['seen'].add(frozenset(b.url_key(x[k]['url']) for k in ('left','right')))
    state['history'] = [first,dict(results=inspect(state,first),outcomes=[])]
    return state


def run(live=False):
    check_protocol()
    states = {row['topic']:branch(row) for row in b.read(BASELINE)['topics']}
    agent.vectors(states)
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        models={t:b.Model(client,OUTPUT/t/'calls',live,reuse=agent.ROOT/t/'calls') for t in states}
        pending=dict(zip(states,pool.map(lambda t:agent.select(models[t],states[t]),states),strict=True))
        scores=agent.score(states,{(t,i,side):d[side] for t in states
                                   for i,(d,_,_) in enumerate(pending[t]) for side in ('left','right')})

        def complete(t):
            s = states[t]
            for i,(d,_,_) in enumerate(pending[t]):
                d['searches']=market_counters.rank(s['bank'],d,{side:scores[t,i,side] for side in ('left','right')})
            agent.finish(models[t],s,pending[t])
            turn=s['history'][-1]
            save(OUTPUT/t/'probe.json',turn)
            leads=[l for l in s['leads'] if l['round']==2]
            for lead in leads:
                lead['assessment']=rate(models[t],blind(lead,s['bank']))
            return dict(topic=t,inspected=len(turn['results']),passages=sum(len(g['ids']) for g in turn['results']),
                        outcomes=[x['reason'] for x in turn['outcomes']],leads=leads,usage=models[t].usage())

        topics=list(pool.map(complete,states))
    summary=stats([x for t in topics for x in t['leads']])
    save(OUTPUT/'probe.json',dict(summary=summary,topics=topics))
    print(summary)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Permit billable Luna cache misses')
    run(parser.parse_args().live)
