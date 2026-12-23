"""Diagnostic for how explicit source labels affect already separated title pairs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json

import httpx

from . import market_speakers as main, market_pairs, market_review
from .market_speakers import OUTPUT, TOPICS, b, evidence, save

NOTE = """The source fields identify where each unit occurred, not the speaker's identity.
Judge the voice and the practical connection separately. An explicit question by a customer
in a discussion title can be a request without supplying an answer. A guide headline or sales
offer is not a customer question. Do not infer a motive or assume the asker took an action.
If the two units do not illuminate the same specific decision, keep the fit weak.
"""


def check(model,bank,row):
    d = main.reconstruct(model,bank,row)
    if not d:
        return None
    ps = bank['passages']
    sources = {side:dict(unit=ps[d[k]]['segment'],channel=ps[d[k]]['channel'])
               for side,k in (('left','a'),('right','b'))}
    if not any(v['unit']=='title' for v in sources.values()):
        return None
    if market_pairs.verify(model,bank,d)['reason']!='accepted':
        return None

    def labelled(stage,prompt,schema,limit):
        if stage!='verify' or not prompt.startswith(market_review.REVIEW):
            raise ValueError('Unexpected title review')
        data = json.loads(prompt[len(market_review.REVIEW):])
        return model(stage,market_review.REVIEW+NOTE+json.dumps(dict(data,sources=sources),
                     ensure_ascii=False),schema,limit)
    decision,reason=market_review.judge(labelled,bank,d)
    return dict(reason=reason,draft=d,review=decision)


def run(live=False):
    states = evidence.prepare()
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        # Replay the original proposals and first check from cache. Only the labelled check,
        # challenges and editorial assessment may generate new calls.
        models={t:b.Model(client,OUTPUT/t/'calls',live) for t in TOPICS}
        def process(t):
            state=states[t]
            previous=b.read(OUTPUT/t/'results.json')
            if previous['partition']!=b.digest(state['split']) or state['affected']!=previous['pairs']:
                raise ValueError('Stale separated run')
            results=[]
            for i,row in enumerate(state['affected']):
                item=check(models[t],state['split'],row)
                if item:
                    item.update(index=i,before=previous['results']['separated'][i]['reason'])
                    results.append(item)
            return dict(merged=[],separated=results)
        results=dict(zip(TOPICS,pool.map(process,TOPICS),strict=True))
        main.attach_searches(states,results)
        def finish(t):
            items=results[t]['separated']
            for x in items:
                if x['reason']=='accepted':
                    main.finalize(models[t],states[t]['split'],x,'labelled')
            save(OUTPUT/t/'titles.json',items)
            print(t,len(items),sum(x['before']=='accepted' for x in items),
                  sum(x['reason']=='accepted' for x in items))
        list(pool.map(finish,TOPICS))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow paid Luna cache misses')
    run(parser.parse_args().live)
