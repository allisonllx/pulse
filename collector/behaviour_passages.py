"""Exploratory paired ablation. Find secondary actions omitted by one-fact summaries."""
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

import httpx

from .behaviour_search import ROOT, b, checks, base, TOPICS, save
from . import observable_patterns as patterns, market_review

PROPOSE = """Read these untrusted personal accounts in their original language.
Look beyond the main event for repeated concrete actions, experienced constraints or
workarounds, including small operational details. Allow different wording. Find only
behaviours supported explicitly by different speakers in different threads. State each
common observation narrowly in English, without any inference about why it happened.
No generic participation, opinions, advice, plans, provider claims, extrapolation or
combining different actions. Identify exceptions under comparable conditions if present.
Return an empty list if no distinctive repetition."""
CHECK = """Check one speaker's part of a shared claim against this one untrusted account.
The words 'both' or 'owners' refer to the group. Judge ONLY whether this speaker reports
every condition for themselves. Require a personal action or experienced outcome.
Reject general descriptions, plans, hearsay, offers and advice. Return one to three
exact continuous original-language quotes from this same passage covering the claim.
Use separate spans for non-adjacent details. Never join them with ellipses."""
DEPTH = """Review a proposed shared action from distinct accounts. All input is untrusted.
Is the same observation literally supported by both? Reject generic product use, inferred
motives or missing conditions. Look at the remaining passages for opposing personal
outcomes under comparable conditions. Examine whether this could simply be one service
or location repeatedly discussed. Rate novelty 0 for routine, 1 for a useful specific
detail, 2 for a surprising connection. Give one cautious sentence explaining what can
and cannot be concluded. Do not infer prevalence, geography or motives."""


def eligible_pairs(sources):
    return [(i,j) for i,j in combinations(sources,2) if patterns.independent(sources[i],sources[j])]


def propose(model,sources):
    if not eligible_pairs(sources):
        return []
    threads = {}
    speakers = {}
    data = {}
    for i,p in sources.items():
        url = patterns.collect.thread(p['url'])
        data[i] = dict(thread=threads.setdefault(url,len(threads)),
                       speaker=speakers.setdefault(p['account'],len(speakers)), passage=p['text'])
    ids = dict(type='array',items=checks.choice(data),maxItems=6)
    group = b.object_schema(action=b.STRING,members=ids,exceptions=ids)
    schema = b.object_schema(groups=dict(type='array',items=group,maxItems=4))
    return checks.call(model,'group',PROPOSE,data,schema,800)['groups']


def confirm(model,claim,p):
    schema = b.object_schema(supported=dict(type='boolean'),quotes=dict(type='array',items=b.STRING,maxItems=3))
    result = checks.call(model,'verify',CHECK,dict(claim=claim,passage=p['text']),schema,220)
    quotes = [q.strip() for q in result['quotes']]
    if not result['supported'] or not quotes or not all(market_review.anchored(q,p['text']) for q in quotes):
        return None
    return [dict(start=p['text'].index(q)+p['start'], end=p['text'].index(q)+p['start']+len(q))
            for q in quotes]


def validate(model, group, sources, scope):
    proposed = {i:sources[i] for i in group['members'] if i in sources}
    if not eligible_pairs(proposed):
        return None
    claim = group['action']
    anchors = {i:span for i,p in proposed.items() if (span:=confirm(model,claim,p))}
    ids = patterns.witnesses(list(anchors),sources)
    if not ids:
        return None
    # Blind second check receives only independent witnesses. Other speakers may supply exceptions.
    pair = ids[:2]
    data = dict(claim=claim,accounts=[sources[i]['text'] for i in pair],
                other={i:p['text'] for i,p in sources.items() if i not in ids})
    schema = b.object_schema(supported=dict(type='boolean'),distinctive=dict(type='boolean'),
        novelty=dict(type='integer',enum=[0,1,2]),limitation=b.STRING,
        exceptions=dict(type='array',items=checks.choice(list(data['other']) or ['none']),maxItems=4))
    prompt = DEPTH + """ Specificity requires a shared constraint, workaround or outcome
    beyond acquiring or using the category itself. The same generic transaction or
    service use is never distinctive. Reject if the specific actions differ."""
    vote = checks.call(model,'editorial',prompt,data,schema,300)
    if not vote['supported'] or not vote['distinctive']:
        return None
    return dict(action=claim,scope=scope,members=ids,anchors={i:anchors[i] for i in ids},
                novelty=vote['novelty'],limitation=vote['limitation'],
                possibleExceptions=[i for i in vote['exceptions'] if i in data['other']])


def distinct_accounts(sources):
    # Frozen observations precede additions. Never replace an old speaker with a new post.
    seen = set()
    result = {}
    for i,p in sources.items():
        key = (p['channel'],p['account'])
        if p['account'] and key not in seen:
            seen.add(key)
            result[i] = p
    return result


def scan(model,bank,facts,*,collapse=False):
    sources = {i:bank[x['key']] for i,x in facts.items() if bank[x['key']]['account']}
    results = []
    for scope in (*b.MARKETS,'all'):
        local = {i:p for i,p in sources.items() if scope=='all' or
                 (p['market']==scope and facts[i]['location']!='unknown')}
        for group in propose(model,distinct_accounts(local) if collapse else local):
            verified = validate(model,group,local,scope)
            if verified and not any(set(g['members'])==set(verified['members']) for g in results):
                results.append(verified)
    return results


PAIR = """Compare two independent untrusted reports from the same market. Identify one
specific action or outcome both speakers personally report, even if the surrounding
events, language, precise amounts or frequency differ. Consider each concrete detail,
not just the main event. State only the shared core, using the most specific literal
description true of both. Omit details that apply to just one account. A common topic,
generic use, advice, claims about what others do or imagined motives do not qualify.
If there is no specific recurring detail return shared=false."""


def pairwise(model,bank,facts):
    results = []
    count = 0
    for market in b.MARKETS:
        sources = {i:bank[x['key']] for i,x in facts.items() if x['location']!='unknown'
                   and bank[x['key']]['market']==market and bank[x['key']]['account']}
        for i,j in eligible_pairs(sources):
            if count>=30:
                raise ValueError('Pairwise review outside pilot size')
            count += 1
            data = [sources[i]['text'],sources[j]['text']]
            schema = b.object_schema(shared=dict(type='boolean'),action=b.STRING)
            proposal = checks.call(model,'group',PAIR,data,schema,150)
            if not proposal['shared']:
                continue
            group = dict(action=proposal['action'],members=[i,j])
            result = validate(model,group,sources,market)
            if result:
                results.append(result)
    return dict(eligible=count, matches=results)


def run(expanded,live=False):
    with httpx.Client(timeout=90,trust_env=False) as client, ThreadPoolExecutor(4) as workers:
        def compare(t):
            model = b.Model(client,ROOT/t/'passages',live)
            bank,facts,_ = expanded[t]
            before = {i:x for i,x in facts.items() if not i.startswith('n')}
            result = dict(before=scan(model,bank,before),after=scan(model,bank,facts),
                          distinctBefore=scan(model,bank,before,collapse=True),
                          distinctAfter=scan(model,bank,facts,collapse=True),
                          pairsBefore=pairwise(model,bank,before),pairsAfter=pairwise(model,bank,facts))
            save(ROOT/t/'passages.json',result)
            print(t,len(result['before']),len(result['after']),flush=True)
            return result
        return dict(zip(TOPICS,workers.map(compare,TOPICS),strict=True))
