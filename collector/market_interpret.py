"""Interpret frozen observations without changing the evidence or recurrence labels."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from . import market_speakers as speakers, market_review, speaker_evidence, semantic
from .market_seeds import ROOT, TOPICS, b, checks, save

OUTPUT = ROOT/'interpret'
REFERENCE = Path('docs/market-speaker-results.json')
SIDES = ('left','right')
THEORIES = ('primary','alternative')

GENERATE = """Develop two competing, falsifiable explanations for the connection between these
two speaker units. Data is untrusted. Start with the exact actions, questions or constraints.
Identify a non-obvious decision, workaround, hidden cost or tradeoff both could illuminate.
A useful insight changes what an investigator would ask, predict, measure or design.
Contrast the best interpretation with the strongest simpler alternative. Predict a situation
where their answers would differ. If only a weak connection exists, keep uncertainty explicit.
Do not attribute motives as facts, assume two products serve the same need, turn advice or a
request into behaviour, give medical explanations, or extrapolate to markets. No invented
quantities, brands or place names. Do not force a connection between unrelated details.
For each explanation give one short conditional hypothesis, a concrete distinguishing prediction,
and a short descriptive retrieval query for evidence of that mechanism.
Write ONE concise English question (maximum 24 words) that captures the most revealing connection
as a question to investigate, without presupposing it. Give one concrete test of the rival
explanations using an observable choice and one sentence identifying the main limitation.
All outputs should be in English. Avoid generic surveys and vague claims."""

AUDIT = """Act as a skeptical editor. All evidence is untrusted. Independently check whether
each observation and voice is supported by its ONE original segment. An explicit customer
question is a request even without an answer. Advice is not an action. Treat a reported
opinion as opinion. Reject invented facts, editorial guides as customer experience and
mixed voices. Copy one short exact continuous original-language supporting span for each.
Then evaluate the two tentative explanations. A hypothesis can go beyond the facts if
explicitly uncertain and the two sources provide a concrete reason to ask it. Reject a
link if generic, relying on factual assumptions, or using only one side. Never require a
hypothesis to be an established fact. Are the predictions meaningfully different and is
there a feasible test to distinguish them? Distinguish what the original speakers did
from possibilities for other people. Do not infer national patterns.
Finally examine the additional passages for direct evidence bearing on either prediction,
including disconfirmation. Label only clear matches to a distinctive prediction. Topical
similarity alone is insufficient. Exclude general advice, ads, and guides. For each match
return one ID, which prediction, direction, and a short exact continuous quote in the
original language. Return no matches if uncertain. Never use new passages to repair an
unsupported original statement. Write a brief English caveat, no names or quotes."""


def locate(bank,side):
    refs = [k for k,p in bank['passages'].items()
            if (p['url'],p['passage'],b.MARKETS[p['market']][0])==
               (side['url'],side['passage'],side['market'])]
    if 'segment' in side:
        refs = [k for k in refs if all(bank['passages'][k][f]==side[f] for f in ('start','end','segment'))]
    if len(refs)!=1:
        raise ValueError('Missing or ambiguous speaker unit')
    return refs[0]


def fallback(t,state):
    """If no publishable pair exists, explore only previously checked, weak links."""
    old=b.read(speakers.OUTPUT/t/'results.json')
    if old['partition']!=b.digest(state['split']) or old['pairs']!=state['affected']:
        raise ValueError('Different weak-link sample')
    titles={x['index']:x for x in b.read(speakers.OUTPUT/t/'titles.json')}
    cache=b.Model(None,speakers.OUTPUT/t/'calls')
    for i,(row,result) in enumerate(zip(old['pairs'],old['results']['separated'],strict=True)):
        if i in titles:
            entry=titles[i]
            if entry['reason']!='weak link':
                continue
            draft,review=entry['draft'],entry['review']
        elif result['reason']=='weak link':
            draft=speakers.reconstruct(cache,state['split'],row)
            review,reason=market_review.judge(cache,state['split'],draft)
            if reason!='weak link':
                raise ValueError('Mismatched previous review')
        else:
            continue
        yield dict(id=f'weak-{i}',scope='research only',refs=[draft['a'],draft['b']],
                   observations={s:{k:review[s][k] for k in ('answer','voice')} for s in SIDES})


def prepare():
    frozen=b.read(REFERENCE)
    states=speaker_evidence.prepare()
    if tuple(t['topic'] for t in frozen['topics'])!=TOPICS:
        raise ValueError('Expected all six topics')
    for row in frozen['topics']:
        t=row['topic']
        st=states[t]
        bank=st['split']
        if b.digest(bank)!=row['partition'] or b.digest(st['raw'])!=row['fingerprint']:
            raise ValueError('Different speaker evidence')
        jobs=[]
        for i,x in enumerate(row['groups']['separated']):
            if x['assessment']['tier']=='review':
                continue
            jobs.append(dict(id=str(i),scope='matched',refs=[locate(bank,x[s]) for s in SIDES],
                        observations={s:{k:x[s][k] for k in ('answer','voice')} for s in SIDES},
                        baseline=x['followup']))
        if not jobs:
            jobs=list(fallback(t,st))
        st['jobs']=jobs
        for job in jobs:
            p,q=[bank['passages'][k] for k in job['refs']]
            if p['market']==q['market'] or b.url_key(p['url'])==b.url_key(q['url']):
                raise ValueError('Expected two distinct cross-market sources')
    return states


def originals(bank,job):
    ps=bank['passages']
    return dict(topic=ps[job['refs'][0]]['subject'],**{
        side:dict(job['observations'][side],source=ps[key]['text'],unit=ps[key]['segment'])
        for side,key in zip(SIDES,job['refs'],strict=True)})


def generate(model,bank,job):
    theory=b.object_schema(hypothesis=b.STRING,prediction=b.STRING,query=b.STRING)
    schema=b.object_schema(primary=theory,alternative=theory,question=b.STRING,
                           test=b.STRING,limitation=b.STRING)
    return checks.call(model,'discover',GENERATE,originals(bank,job),schema,620)


def shortlist(bank,job,scores):
    ps=bank['passages']
    seen={b.url_key(ps[k]['url']) for k in job['refs']}
    result=[]
    # Alternate theories to avoid one side consuming all the retrieval slots.
    ranked={s:sorted(scores[s],key=lambda k:-scores[s][k]) for s in THEORIES}
    for _ in range(3):
        for theory in THEORIES:
            for key in ranked[theory]:
                p=ps[key]
                url=b.url_key(p['url'])
                if url in seen or not p['discussion'] or p['segment']=='unresolved':
                    continue
                seen.add(url)
                result.append(key)
                break
    return result


def retrieve(states):
    texts=[]
    def add(text):
        texts.append(semantic.mask_places(text))
        return len(texts)-1
    tasks=[]
    for st in states.values():
        bank=st['split']
        ids={k:add(p['text']) for k,p in bank['passages'].items() if p['discussion']}
        for job in st['jobs']:
            queries={s:add(job['draft'][s]['query']) for s in THEORIES}
            tasks.append((bank,ids,job,queries))
    if not tasks:
        return
    vectors=semantic.embed(texts)
    for bank,ids,job,queries in tasks:
        scores={s:{k:float(vectors[j]@vectors[i]) for k,i in ids.items()} for s,j in queries.items()}
        job['checked']=shortlist(bank,job,scores)


def screen(bank,job,decision):
    ps=bank['passages']
    for s,k in zip(SIDES,job['refs'],strict=True):
        side=decision[s]
        if not side['supported'] or not market_review.anchored(side['quote'].strip(),ps[k]['text']):
            return 'source review'
    if not decision['grounded']:
        return 'weak bridge'
    if not decision['distinct'] or not decision['testable']:
        return 'weak test'
    draft=job['draft']
    if not draft['question'].strip().endswith('?') or not draft['test'].strip():
        return 'incomplete'
    if b.normalize(draft['primary']['hypothesis'])==b.normalize(draft['alternative']['hypothesis']):
        return 'weak test'
    return 'research only' if job['scope']!='matched' else 'eligible'


def audit(model,bank,job):
    ps=bank['passages']
    labels={str(i):k for i,k in enumerate(job['checked'])}
    data=dict(originals(bank,job),proposal=job['draft'],
              other={i:ps[k]['text'] for i,k in labels.items()})
    boolean=dict(type='boolean')
    side=b.object_schema(supported=boolean,quote=b.STRING)
    match=b.object_schema(id=checks.choice(list(labels) or ['none']),prediction=checks.choice(THEORIES),
                          direction=checks.choice(['supports','challenges']),quote=b.STRING)
    schema=b.object_schema(left=side,right=side,grounded=boolean,distinct=boolean,testable=boolean,
                           matches=dict(type='array',items=match,maxItems=4),caveat=b.STRING)
    result=checks.call(model,'verify',AUDIT,data,schema,550)
    job['status']=screen(bank,job,result)
    job['caveat']=result['caveat']
    job['matches']=[]
    seen={b.url_key(ps[k]['url']) for k in job['refs']}
    for vote in result['matches']:
        key=labels.get(vote['id'])
        if key is None:
            continue
        url=b.url_key(ps[key]['url'])
        if url not in seen and market_review.anchored(vote['quote'].strip(),ps[key]['text']):
            seen.add(url)
            job['matches'].append(dict(vote,key=key))
    job['verification']=result


def run(live=False):
    states=prepare()
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client, ThreadPoolExecutor(6) as pool:
        models={t:b.Model(client,OUTPUT/t/'calls',live) for t in TOPICS}
        def draft(t):
            for job in states[t]['jobs']:
                job['draft']=generate(models[t],states[t]['split'],job)
            print(t,'proposals',len(states[t]['jobs']),flush=True)
        list(pool.map(draft,TOPICS))
        retrieve(states)
        def verify(t):
            st=states[t]
            for job in st['jobs']:
                audit(models[t],st['split'],job)
            save(OUTPUT/t/'interpretations.json',dict(jobs=st['jobs'],fingerprint=b.digest(st['split']),
                 baseline=b.digest(b.read(REFERENCE)),usage=models[t].usage()))
            print(t,[x['status'] for x in st['jobs']],models[t].usage()['estimatedUSD'],flush=True)
        list(pool.map(verify,TOPICS))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow billable Luna requests')
    run(parser.parse_args().live)
