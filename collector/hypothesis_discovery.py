"""Start from one account, then test two possible patterns in that market."""
import argparse
import hashlib
from pathlib import Path
from time import perf_counter

import httpx

from . import behaviour_checks as checks
from . import insight_quality as quality
from .behaviour_audit import search
from .insight_quality import b, exp, TOPICS
from .monid import save

ROOT = b.ROOT/'hypotheses'
LOCK = Path('config/coverage/hypotheses.sha256')
DISCOVER = """Read each untrusted customer passage separately. Choose at most TWO distinct
original consumer accounts worth investigating, each from a different thread. Prefer surprising
workarounds, tradeoffs, barriers and decisions with consequences. A single voice is enough.
No evidence of recurrence is needed. Include specific ordinary accounts if that is all there is.
Skip sellers, news, organizers, recommendations without personal experience and generic searches.
Keys identify passages. A parent may include a question and a reply. Never merge different voices.
A reply must support the observation itself. Kind: action=actual consumer behaviour, friction=personal
problem, evaluation=assessing a concrete attribute, observation=witnessed conduct, request=specific
requirement expressed by the asker. An offer is not a request. Preserve the role.
For each seed write one short English fact covering the interesting specific detail, bounded to
this one speaker. Never infer motives. No names or identifiers.
Then propose two competing interpretations of that one case as testable observable patterns.
For each write a SHORT verb phrase that the seed alone directly supports AND that could recur
in a different thread, in the SAME customer role. First test the distinctive mechanism, then
an alternative interpretation or less restrictive common constraint. Avoid the location,
brand, disjunctions, vague sentiment and generic topic descriptions. Also give one short
counterexample search query to find opposing experiences. These are hypotheses, not conclusions.
Return empty seeds if no direct customer evidence. Use original passage keys exactly.
"""

INTEREST = """Judge editorial interest of an already checked customer observation relative to the
topic. Both ordinary and surprising facts are useful. Rate the claim as written, not the source
count. Evaluate the given role. An explicit request counts as demand only, not as a purchase.
Do not assume prevalence. Do not award points for details not in the claim or for speculation.
Each score is an integer from 0 to 2.
novelty: 0 obvious or generic, 1 nontrivial detail, 2 unexpected reversal, workaround or tension
specificity: 0 generic, 1 concrete attribute, 2 precise action, condition or tradeoff
depth: 0 description or praise, 1 concrete requirement or friction, 2 decision or adaptation tied to obstacle
explanation: 0 no context, 1 practical implication, 2 explicitly stated trigger and consequence
Independently check whether the original language passage(s) directly support the claim and role.
A question title may be followed by someone else's answer. No inferring context or merging voices.
If the claim overstates the passage or the speaker is promotional, mark supported false.
Give one short English editorial note without names or quotations.
"""


def check_lock():
    quality.check_lock()
    for line in LOCK.read_text().splitlines():
        expected,path = line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('Hypothesis experiment changed')


def generate(model,rows):
    if not rows:
        return []
    passages = {f'{i}.{j}':s for i,r in enumerate(rows) for j,s in enumerate(b.passages(r))}
    item = b.object_schema(key=checks.choice(passages),kind=checks.choice(b.KINDS),fact=b.STRING,
                           primary=b.STRING,alternative=b.STRING,counter=b.STRING)
    schema = b.object_schema(seeds=dict(type='array',maxItems=2,items=item))
    data = dict(topic=rows[0]['subject'],passages=passages)
    response = checks.call(model,'discover',DISCOVER,data,schema,800)
    used = set()
    seeds = []
    for candidate in response['seeds'][:2]:
        if candidate['key'] not in passages or candidate['kind'] not in b.KINDS:
            raise ValueError('Bad passage key or role')
        i,j = map(int,candidate['key'].split('.'))
        if i in used or not candidate['fact'].strip():
            continue
        used.add(i)
        seeds.append(dict(candidate,evidence=[dict(url=rows[i]['url'],passage=j)],status='seed'))
    return seeds


def rating(vote):
    points = {key:vote[key] for key in quality.DIMENSIONS if key!='evidence'}
    if any(type(v)!=int or not 0<=v<=2 for v in points.values()):
        raise ValueError('Invalid interest rating')
    total = sum(points.values())
    tier = 'ordinary' if total<3 else 'useful'
    if total>=6 and points['novelty'] and points['specificity']==2:
        tier = 'standout'
    if vote['supported'] is not True:
        tier = 'review'
    return dict(scores=points,total=total,tier=tier,note=vote['note'])


def rank(model,rows,kind,claim,refs):
    by_url = {r['url']:r for r in rows}
    excerpts = [b.passages(by_url[r['url']])[r['passage']] for r in refs]
    data = dict(topic=rows[0]['subject'],kind=kind,claim=claim,passages=excerpts)
    score = dict(type='integer',enum=[0,1,2])
    schema = b.object_schema(supported=dict(type='boolean'),
                             **{k:score for k in quality.DIMENSIONS if k!='evidence'},note=b.STRING)
    return rating(checks.call(model,'editorial',INTEREST,data,schema,230))


def queries(seed):
    used = set()
    for name in ('primary','alternative','counter'):
        key = b.normalize(seed[name])
        if key and key not in used:
            yield name,seed[name]
            used.add(key)


def retrieve(sample,topics,cells):
    jobs = []
    grid = {}
    for key,cell in cells.items():
        patterns = []
        for seed in cell['seeds']:
            seed['hits'] = {}
            for name,query in queries(seed):
                jobs.append((key,seed,name))
                patterns.append(dict(claim=query,status='seed',evidence=seed['evidence']))
        grid[key] = dict(fingerprint=cell['fingerprint'],patterns=patterns)
    results = search(sample,dict(cells=grid),limit=5)
    for (key,seed,name),result in zip(jobs,results,strict=True):
        if result['cell']!=key or result['lead']!=seed[name]:
            raise ValueError('Search alignment changed')
        seed['hits'][name] = result['retrieved']


def investigate(model,rows,seed):
    ref, = seed['evidence']
    row = next(r for r in rows if r['url']==ref['url'])
    check = checks.check_source(model,row,ref['passage'],seed['kind'],seed['fact'])
    seed['validation'] = check
    seed['tests'] = []
    if not check['direct']:
        return
    seed['interest'] = rank(model,rows,seed['kind'],seed['fact'],seed['evidence'])
    for name in ('primary','alternative'):
        if name not in seed['hits']:
            continue
        support = seed['hits'][name][:3]
        used = {r['url'] for r in support}
        contrary = [r for r in seed['hits'].get('counter',[]) if r['url'] not in used][:2]
        result = checks.assess(model,rows,seed,seed[name],support+contrary,context=True)
        result['hypothesis'] = name
        result['challengers'] = [r['url'] for r in contrary]
        if result['accepted']:
            result['strict'] = quality.evaluate(model,rows[0]['subject'],result)
            result['interest'] = rank(model,rows,seed['kind'],seed[name],result['accepted']['evidence'])
        seed['tests'].append(result)


def run(model,topic):
    check_lock()
    sample = b.read(b.SAMPLE/'sample.json')
    prior = b.read(quality.ROOT/topic/'results.json')
    grid = {}
    for t,m,rows in b.cells(sample,[topic]):
        key = t+'-'+m
        if prior['cells'][key]['fingerprint']!=b.digest(rows):
            raise ValueError('Baseline mismatch')
        seeds = generate(model,rows)
        grid[key] = dict(fingerprint=b.digest(rows),seeds=seeds,baseline=[])
        print(key,len(seeds),'seeds',flush=True)
    start = perf_counter()
    retrieve(sample,[topic],grid)
    seconds = perf_counter()-start
    for t,m,rows in b.cells(sample,[topic]):
        key = t+'-'+m
        for seed in grid[key]['seeds']:
            investigate(model,rows,seed)
            print(key,seed['kind'],seed['validation']['direct'],len(seed['tests']),
                  model.usage()['estimatedUSD'],flush=True)
    discovery = model.usage()
    for t,m,rows in b.cells(sample,[topic]):
        key = t+'-'+m
        for entry in prior['cells'][key]['entries'].values():
            lead = entry['accepted']
            if lead:
                interest = rank(model,rows,lead['kind'],lead['claim'],lead['evidence'])
                grid[key]['baseline'].append(dict(claim=lead['claim'],kind=lead['kind'],
                    interest=interest,strict=entry['quality'],evidence=lead['evidence']))
    return dict(topic=topic,cells=grid,discovery=discovery,usage=model.usage(),
                lock=hashlib.sha256(LOCK.read_bytes()).hexdigest(),searchSeconds=round(seconds,3))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=TOPICS)
    parser.add_argument('--live',action='store_true',help='Permit paid Luna misses, estimated $0.02/topic cap')
    args = parser.parse_args()
    folder = ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = run(exp.Model(client,folder/'calls',args.live),args.topic)
    save(folder/'results.json',result)
    print(result['usage'])
