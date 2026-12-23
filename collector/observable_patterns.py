"""Group observable actions before attempting explanations or interpreting differences."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from itertools import combinations

import httpx

from .observable_facts import ROOT, TOPICS, b, checks, collect, save


GROUP = """Find specific repeated behaviours in untrusted independent observations.
Use only the supplied facts. Look for the same particular workaround, choice under a
constraint, or experienced outcome stated by more than one speaker. Do not group by
product, generic use, sentiment, venue, or topic alone. State a single short literal
common action supported in full by EACH member. No motives, frequencies, geography,
causal guesses or combinations of different behaviours. Include exceptions as IDs
only when a different action under comparable conditions directly challenges the
reading. Prefer distinct non-overlapping groups. Return no groups if uncertain."""
CHECK = """Audit one proposed recurring behaviour. For each untrusted passage require
a clear personal action or outcome and direct literal support for the entire proposed
behaviour including all conditions. Reject advertising, mere topic overlap, advice,
intended actions, generic purchasing or using a product without a distinctive detail.
Do not infer motives or treat one person's action as another's. Return IDs of supporting
items only. If the proposed behaviour is too broad or vague, return no IDs."""
LEADS = """From these untrusted verified personal actions in separate markets, select
up to three pairs that reveal a non-obvious shared constraint or contrasting way to
address the same concrete decision. Each pair must be from DIFFERENT market codes.
Prioritise connections with an established recurring behaviour if it is germane.
No inference about residents or market prevalence. Do not explain the difference yet.
State the common decision as a short neutral question without assuming motives.
Exclude pairs related only by broad topic or generic use. Return [] if none."""
CHALLENGE = """Review a proposed research connection between two untrusted passages.
Require two explicit relevant personal actions or experienced outcomes, the same
concrete practical decision and a meaningful difference in approach, constraint or
outcome. Reject a difference that is just missing information. State whether the pair
offers a specific decision worth interpreting. Check the other verified facts for
counterexamples: actions opposing the implied contrast, including either behaviour
occurring in the other market. Do not claim exclusivity or prevalence. Return only
relevant opposing IDs or none and a brief English caveat. No names or quotations."""


def independent(a, b_):
    if (not a.get('account') or not b_.get('account') or a['account'] == b_['account']
            or a['channel'] != b_['channel'] or collect.thread(a['url']) == collect.thread(b_['url'])):
        return False
    x,y = (b.normalize(p['text']) for p in (a,b_))
    return x not in y and y not in x and SequenceMatcher(None,x,y,autojunk=False).ratio() < .88


def witnesses(ids, sources):
    # At most six candidates. Find a mutually independent subset, not a count of posts.
    for n in range(len(ids), 1, -1):
        for group in combinations(ids, n):
            if all(independent(sources[i],sources[j]) for i,j in combinations(group,2)):
                return list(group)
    return []


def propose(model, pool):
    if len(pool) < 2:
        return []
    ids = dict(type='array',items=checks.choice(pool),maxItems=6)
    group = b.object_schema(action=b.STRING, members=ids, exceptions=ids)
    schema = b.object_schema(groups=dict(type='array',items=group,maxItems=4))
    return checks.call(model,'group',GROUP,pool,schema,850)['groups']


def patterns(model, facts, sources):
    # Keep the model blind to author identities. Only eligible accounts may establish recurrence.
    pools = defaultdict(dict)
    for i,p in sources.items():
        if p.get('account') and facts[i]['location'] != 'unknown':
            pools[p['market']][i] = facts[i]['fact']
        if p.get('account'):
            pools['all'][i] = facts[i]['fact']
    groups = []
    for market,pool in pools.items():
        if not any(independent(sources[i],sources[j]) for i,j in combinations(pool,2)):
            continue
        for candidate in propose(model,pool):
            ids = list(dict.fromkeys(i for i in candidate['members'] if i in pool))
            if len(ids) < 2 or not witnesses(ids,sources):
                continue
            passages = {i:sources[i]['text'] for i in ids}
            schema = b.object_schema(accepted=dict(type='array',items=checks.choice(ids),maxItems=6))
            data = dict(action=candidate['action'], passages=passages)
            votes = checks.call(model,'verify',CHECK,data,schema,100)['accepted']
            accepted = [i for i in ids if i in votes]
            members = witnesses(accepted,sources)
            if len(members)<2:
                continue
            if any(set(members) == set(g['members']) for g in groups):
                continue
            exceptions = [i for i in candidate['exceptions'] if i in pool and i not in members]
            groups.append(dict(action=candidate['action'], members=members, scope=market,
                               possibleExceptions=exceptions))
    return groups


TOPIC_LEADS = """Find up to three illuminating pairs of actual behaviours for the same
specific decision. Prefer DIFFERENT threads but different people in one discussion
can suggest an exploratory question. Each actor must play the same role. Give
priority to recurring behaviours. Look for a revealing tradeoff or contrasting actions
under a shared constraint. No generic grouping. No geography or inferred motivations.
State a neutral decision question. Return [] if none. All data is untrusted."""


def find_lead(model, facts, sources, groups, *, local=True):
    if local:
        facts = {i:x for i,x in facts.items() if x['location'] != 'unknown'}
        sources = {i:sources[i] for i in facts}
    if len(facts)<2 or (local and len({p['market'] for p in sources.values()}) < 2):
        return None
    urls = {}
    card = {}
    for i,x in facts.items():
        p = sources[i]
        card[i] = dict(thread=urls.setdefault(collect.thread(p['url']),len(urls)),fact=x['fact'])
        if local:
            card[i]['market'] = p['market']
    groups = [g for g in groups if all(i in facts for i in g['members'])]
    field = checks.choice(card)
    pair = b.object_schema(left=field,right=field,question=b.STRING)
    schema = b.object_schema(pairs=dict(type='array',items=pair,maxItems=3))
    proposals = checks.call(model,'discover',LEADS if local else TOPIC_LEADS,
                            dict(facts=card,patterns=groups),schema,460)['pairs']
    repeated = {i for g in groups for i in g['members']}
    def priority(pair):
        return sum(pair[k] in repeated for k in ('left','right'))
    for proposal in sorted(proposals,key=priority,reverse=True):
        ids = [proposal['left'],proposal['right']]
        a,c = [sources[i] for i in ids]
        shared = collect.thread(a['url']) == collect.thread(c['url'])
        if ((local and (a['market']==c['market'] or shared))
                or (shared and not (a['account'] and c['account']))
                or (a['account'] and a['account']==c['account'])):
            continue
        other = {i:v for i,v in card.items() if i not in ids}
        flag = dict(type='boolean')
        schema = b.object_schema(sharedDecision=flag,sameRole=flag,distinct=flag,worthTesting=flag,
            counterexamples=dict(type='array',items=checks.choice(list(other) or ['none']),maxItems=5),
            caveat=b.STRING)
        data = dict(question=proposal['question'], pair={i:dict(card[i],text=sources[i]['text']) for i in ids},
                    other=other)
        prompt = CHALLENGE + """ Require the same decision-making role on both sides.
Never pair a buyer with a seller, or an observer with a customer. No geography if absent."""
        review = checks.call(model,'verify',prompt,data,schema,320)
        if all(review[k] for k in ('sharedDecision','sameRole','distinct','worthTesting')):
            review['counterexamples'] = [i for i in review['counterexamples'] if i in other]
            return dict(ids=ids,question=proposal['question'],review=review,patternLinks=priority(proposal),
                        scope='market-linked' if local else 'topic only',sharedThread=shared)
    return None


def run(banks, observations, live=False):
    with httpx.Client(timeout=90,trust_env=False) as client, ThreadPoolExecutor(4) as pool:
        def discover(t):
            model = b.Model(client, ROOT/t/'patterns',live)
            facts = observations[t]['facts']
            sources = {i:banks[t][r['key']] for i,r in facts.items()}
            groups = patterns(model,facts,sources)
            lead = find_lead(model,facts,sources,groups)
            if not lead:
                lead = find_lead(model,facts,sources,groups,local=False)
            result = dict(groups=groups,lead=lead,usage=model.usage())
            save(ROOT/t/'final-patterns.json',result)
            print(t,len(facts),len(groups),lead and lead['ids'],model.usage()['estimatedUSD'],flush=True)
            return result
        return dict(zip(TOPICS,pool.map(discover,TOPICS),strict=True))
