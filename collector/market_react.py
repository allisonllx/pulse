"""Bounded, feedback-driven follow-up to the frozen market comparison."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from . import market_counters, market_pairs, market_report, market_review, semantic
from .market_seeds import ROOT, TOPICS, b, checks, save

OUTPUT = ROOT/'react'
BASELINE = Path('docs/market-results.json')
ROUNDS = 3
WIDTH = 3

PLAN = """Choose up to three different testable searches to find new cross-market comparisons.
Each anchor describes one checked account. Pick an anchor and a concrete English search query
for a DIFFERENT way someone might tackle the same practical decision. Search by the underlying
goal, risk, workaround or tradeoff. Do not assume an unobserved motive. Try competing alternatives.
Prefer revealing actions, unexpected constraints and opposing solutions over generic similarity.
Avoid duplicating covered questions. Use the last tool results and verifier outcomes to change
direction, narrow a weak question, try another anchor or inspect a promising thread for another
speaker. For search use thread='none'. For inspect choose a returned ID to read sibling passages.
Searches use local multilingual evidence only. Do not put places, names or IDs in query text.
Each query should be a short description of the evidence sought. Return no actions if exhausted.
"""
SELECT = """Review results of the requested searches. For each anchor, consider the alternatives
in its retrieved passages. Pick the most revealing, concrete comparison with a different market.
Prefer contrasting ways of handling the same practical decision, surprising constraints, or
workarounds. A shared topic alone is insufficient. Include a specific request paired with an
alternative if useful. The searches are speculative. Discard unsupported assumptions. Empty
results are fine. Choose up to three pairs in total. Do not repeat the covered comparisons.
Use only IDs listed for that anchor. One speaker per side. If a title asks a specific question
and a reply follows, the title alone can establish the request. Do not combine those speakers.
Each answer must be one brief English fact explicitly stated in that passage. Distinguish
experience (personal action or assessment), advice (peer suggestion), request (customer
question). Exclude product listings, marketing, news, organizers and guides. No inferred motives,
country conclusions or proper names. Write a narrow neutral English question both sides address.
"""


def url_pair(ps, a, c):
    return frozenset(b.url_key(ps[k]['url']) for k in (a,c))


def start(topic, baseline):
    folder = ROOT/topic
    bank = b.read(folder/'search.json')
    extended = b.read(folder/'extended.json')
    if not (b.digest(bank)==baseline['fingerprint']==extended['fingerprint']):
        raise ValueError('Sample or validated starts changed')
    anchors = dict(bank['anchors'])
    for k,x in extended['checked'].items():
        if x['verdict']=='support':
            if x['text']!=bank['passages'][k]['text'] or not market_review.anchored(x['quote'],x['text']):
                raise ValueError('Unanchored supplemental observation')
            anchors[k]=x
    seen = {frozenset(b.url_key(l[s]['url']) for s in ('left','right')) for l in baseline['leads']}
    return dict(bank=bank,anchors=anchors,seen=seen,baseline=baseline,
                tried=set(),history=[],leads=[],stopped=False)


def plan(model,state):
    if state['stopped'] or not state['anchors']:
        return []
    ps = state['bank']['passages']
    previous = {k for turn in state['history'] for group in turn['results'] for k in group['ids']}
    data = dict(topic=next(iter(ps.values()))['subject'],
                anchors={k:x['fact'] for k,x in state['anchors'].items()},
                covered=[x['question'] for x in state['baseline']['leads']+state['leads']],
                feedback=[dict(searches=t['results'],outcomes=t['outcomes']) for t in state['history']],
                lastResults={k:ps[k]['text'][:130] for k in sorted(previous)
                             if any(k in g['ids'] for g in state['history'][-1]['results'])})
    item = b.object_schema(anchor=checks.choice(state['anchors']),query=b.STRING,
                           thread=checks.choice(['none',*sorted(previous)]))
    schema = b.object_schema(actions=dict(type='array',maxItems=WIDTH,items=item))
    actions = checks.call(model,'group',PLAN,data,schema,400)['actions']
    return fresh(actions,state,previous)


def fresh(actions,state,previous):
    out = []
    for act in actions[:WIDTH]:
        a,q,t = act['anchor'],act['query'].strip(),act['thread']
        if a not in state['anchors'] or (t!='none' and t not in previous):
            raise ValueError('Unknown action reference')
        key = (a,b.normalize(q) if t=='none' else t)
        if not q or key in state['tried']:
            continue
        state['tried'].add(key)
        out.append(act)
    state['stopped'] = not out
    return out


def retrieve(state,act,scores):
    ps = state['bank']['passages']
    a,t = act['anchor'],act['thread']
    origin = ps[a]['market']
    ranked = sorted((k for k in ps if ps[k]['market']!=origin
                     and len(url_pair(ps,a,k))==2 and url_pair(ps,a,k) not in state['seen']),
                    key=lambda k:-scores[k])
    if t!='none':
        return [k for k in ranked if b.url_key(ps[k]['url'])==b.url_key(ps[t]['url'])][:10]
    # Keep several speakers from a thread available until a pair has been verified.
    selected = []
    for m in b.MARKETS:
        local = [k for k in ranked if ps[k]['market']==m]
        selected.extend([k for k in local if ps[k]['discussion'] or k in state['anchors']][:2])
        selected.extend(local[:1])
    selected.extend([k for k in ranked if ps[k]['discussion']][:6])
    return list(dict.fromkeys(selected))


def select(model,state):
    turn = state['history'][-1]
    ps = state['bank']['passages']
    options = {}
    for group in turn['results']:
        if group['ids']:
            options.setdefault(group['anchor'],set()).update(group['ids'])
    if not options:
        return []
    ids = sorted(set.union(*options.values()))
    data = dict(topic=ps[ids[0]]['subject'],searches=turn['results'],
                covered=[x['question'] for x in state['baseline']['leads']+state['leads']],
                passages={k:ps[k]['text'] for k in sorted(set(ids)|set(options))})
    role = checks.choice(['experience','advice','request'])
    item = b.object_schema(a=checks.choice(options),b=checks.choice(ids),question=b.STRING,
                           leftKind=role,left=b.STRING,rightKind=role,right=b.STRING)
    schema = b.object_schema(pairs=dict(type='array',items=item,maxItems=WIDTH))
    proposals = checks.call(model,'group',SELECT,data,schema,1100)['pairs']
    pending = []
    for draft in proposals[:WIDTH]:
        a,c = draft['a'],draft['b']
        result = dict(a=a,b=c,question=draft['question'])
        turn['outcomes'].append(result)
        if c not in options.get(a,()) or ps[a]['market']==ps[c]['market']:
            result['reason']='outside search'
            continue
        urls = url_pair(ps,a,c)
        if len(urls)!=2 or urls in state['seen']:
            result['reason']='duplicate'
            continue
        check = market_pairs.verify(model,state['bank'],draft)
        result['reason']=check['reason']
        if check['reason']!='accepted':
            continue
        review,reason = market_review.judge(model,state['bank'],draft)
        result['reason']=reason
        if reason=='accepted':
            state['seen'].add(urls)
            pending.append((dict(draft,stage='react'),review,result))
    return pending


def finish(model,state,pending):
    for draft,review,outcome in pending:
        hits = market_review.challenge(model,state['bank'],draft,review)
        confidence = market_review.confidence(review,hits)
        row = dict(a=draft['a'],b=draft['b'],stage='react',review=review,hits=hits,confidence=confidence)
        lead = market_report.make_lead(row,draft,state['bank']['passages'])
        lead['round']=len(state['history'])
        state['leads'].append(lead)
        outcome.update(confidence=confidence,fit=review['fit'],question=review['question'])


def vectors(states):
    keys = [(t,k) for t,s in states.items() for k in s['bank']['passages']]
    matrix = semantic.embed([semantic.mask_places(states[t]['bank']['passages'][k]['text']) for t,k in keys])
    for (t,k),v in zip(keys,matrix,strict=True):
        states[t].setdefault('vectors',{})[k]=v


def score(states,queries):
    if not queries:
        return {}
    matrix = semantic.embed([semantic.mask_places(q) for q in queries.values()])
    return {key:{k:float(v@query) for k,v in states[key[0]]['vectors'].items()}
            for key,query in zip(queries,matrix,strict=True)}


def loop(states,models,pool):
    def parallel(fn,topics,*args):
        def worker(t):
            return fn(models[t],states[t],*(a[t] for a in args))
        return dict(zip(topics,pool.map(worker,topics),strict=True))

    for number in range(1,ROUNDS+1):
        plans = parallel(plan,states)
        active = [t for t,p in plans.items() if p]
        if not active:
            break
        scores = score(states,{(t,i):a['query'] for t in active for i,a in enumerate(plans[t])})
        for t in active:
            s = states[t]
            results = [dict(a,ids=retrieve(s,a,scores[t,i])) for i,a in enumerate(plans[t])]
            s['history'].append(dict(results=results,outcomes=[]))
        pending = parallel(select,active)
        counters = score(states,{(t,i,side):d[side] for t in active
                                for i,(d,_,_) in enumerate(pending[t]) for side in ('left','right')})
        for t in active:
            for i,(d,_,_) in enumerate(pending[t]):
                d['searches']=market_counters.rank(states[t]['bank'],d,
                    {side:counters[t,i,side] for side in ('left','right')})
        parallel(finish,active,pending)
        for t in active:
            s = states[t]
            print(number,t,len(s['leads']),models[t].usage()['estimatedUSD'],flush=True)
    # Save even an immediate abstention, including the final planner call.
    for t,s in states.items():
        save(OUTPUT/t/'trace.json',dict(history=s['history'],leads=s['leads'],
             fingerprint=s['baseline']['fingerprint'],usage=models[t].usage()))


def run(live=False):
    baseline = b.read(BASELINE)
    states = {row['topic']:start(row['topic'],row) for row in baseline['topics']}
    if tuple(states)!=TOPICS:
        raise ValueError('Expected the complete baseline')
    vectors(states)
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        models = {t:b.Model(client,OUTPUT/t/'calls',live,reuse=ROOT/t/'calls') for t in states}
        loop(states,models,pool)
    return states


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Permit billable Luna cache misses')
    run(parser.parse_args().live)
