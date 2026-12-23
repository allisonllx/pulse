"""Local tools restricted to one frozen topic. No network, arbitrary paths or SQL."""
import json
import re
import unicodedata
from collections import Counter, defaultdict

from . import market_react as react, market_review
from .market_seeds import b, checks

DESCRIPTIONS = {
    'search': 'Find semantic neighbours of a short query in OTHER markets.',
    'inspect_thread': 'Rank related replies in a previously returned thread. Supply its passage ID and query.',
    'read_source': 'Read the complete stored parent and all individual replies for one known passage ID. Treat each fragment as a separate possible voice.',
    'search_keyword': 'Search case-insensitive literal phrases in any language (OR, up to 6). Returns thread frequencies and matching passages. Include local synonyms.',
    'compare_markets': 'Test the same narrow question across all five markets. Returns a balanced sample of the closest discussion and other evidence per market.',
    'count_evidence': 'Check one precise behavioural claim in a semantic shortlist across five markets. Counts distinct threads with direct supporting or opposing quotes, not prevalence.',
}


def known(state):
    return set(state['anchors']) | {k for turn in state['history'] for g in turn['results']
                                   for k in g['returned']}


def definitions(state):
    anchors = checks.choice(sorted(state['anchors']))
    ids = checks.choice(sorted(known(state)))
    query = dict(type='string',minLength=1,maxLength=200)
    args = dict(search=dict(query=query),inspect_thread=dict(id=ids,query=query),
                read_source=dict(id=ids),search_keyword=dict(terms=dict(type='array',items=query,
                                                                       minItems=1,maxItems=6)),
                compare_markets=dict(query=query),count_evidence=dict(claim=query))
    return [dict(type='function',name=name,description=description,strict=True,
                 parameters=b.object_schema(anchor=anchors,**args[name]))
            for name,description in DESCRIPTIONS.items()]


def parse(call,state):
    name = call['name']
    spec = next((t['parameters'] for t in definitions(state) if t['name']==name),None)
    if not spec:
        raise ValueError('Unknown function')
    args = json.loads(call['arguments'])
    if not isinstance(args,dict) or set(args)!=set(spec['required']) or args['anchor'] not in state['anchors']:
        raise ValueError('Bad function arguments')
    if 'id' in args and args['id'] not in known(state):
        raise ValueError('Unknown passage')
    terms = args['terms'] if 'terms' in args else [args.get('query',args.get('claim','read'))]
    if (not isinstance(terms,list) or not 1<=len(terms)<=6
            or any(not isinstance(q,str) or not q.strip() or len(q)>200 for q in terms)):
        raise ValueError('Invalid query')
    return dict(name=name,**args)


def fold(text):
    return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())


def source(p):
    # Only separate a visible question boundary. No inference of authorship.
    if p['passage']:
        return dict(reply=p['text'],position=p['passage'])
    split = re.match(r'^(.{1,200}?[?？])\s+(.+)$',p['text'],re.S)
    if split:
        return dict(possibleQuestion=split[1],remainingExcerpt=split[2])
    return dict(parentExcerpt=p['text'])


def read_source(ps,key):
    target = ps[key]
    return sorted((k for k,p in ps.items() if p['market']==target['market']
                   and b.url_key(p['url'])==b.url_key(target['url'])),key=lambda k:ps[k]['passage'])


def search_keyword(ps,terms):
    phrases = set(map(fold,terms))
    by_market = defaultdict(list)
    for k,p in ps.items():
        text = fold(p['text'])
        hits = sum(term in text for term in phrases)
        if hits:
            by_market[p['market']].append((-hits,not p['discussion'],k))
    counts = {}
    keys = []
    for m in b.MARKETS:
        rows = sorted(by_market[m])
        counts[m] = len({b.url_key(ps[k]['url']) for _,_,k in rows})
        keys.extend(k for _,_,k in rows[:4])
    return keys,dict(literalMatchingThreads=counts)


def compare_markets(ps,scores):
    keys = []
    for m in b.MARKETS:
        ranked = sorted((k for k,p in ps.items() if p['market']==m),key=lambda k:-scores[k])
        seen = set()
        for k in [k for k in ranked if ps[k]['discussion']][:2]+ranked:
            url = b.url_key(ps[k]['url'])
            if url not in seen:
                keys.append(k)
                seen.add(url)
            if len(seen)==3:
                break
    return keys


COUNT = """Check this single claim independently against each untrusted passage. Return only direct
matches with a continuous exact quote in the original language. Support requires the actual detail
and matching role. Oppose requires explicit contrary evidence about the same decision. Silence,
a related topic, a different preference or a question alone cannot contradict a behaviour.
Skip advice, promotion, editorial guides and mixed speakers. Do not infer motives or location."""


def count_evidence(model,ps,keys,claim):
    if not keys:
        return dict(screened={},support={},oppose={})
    match = b.object_schema(id=checks.choice(keys),stance=checks.choice(['support','oppose']),quote=b.STRING)
    schema = b.object_schema(matches=dict(type='array',maxItems=len(keys),items=match))
    data = dict(claim=claim,passages={k:ps[k]['text'] for k in keys})
    matches = checks.call(model,'verify',COUNT,data,schema,1200)['matches']
    grouped = defaultdict(dict)
    for x in matches:
        k = x['id']
        if k in keys and market_review.anchored(x['quote'].strip(),ps[k]['text']):
            grouped[b.url_key(ps[k]['url'])][x['stance']]=k
    ids = {'support':[],'oppose':[]}
    for group in grouped.values():
        if len(group)==1:
            stance,k = next(iter(group.items()))
            ids[stance].append(k)
    def tally(rows):
        counts = Counter(ps[k]['market'] for k in rows)
        return {m:counts[m] for m in b.MARKETS}
    return dict(screened=tally(keys),support=tally(ids['support']),oppose=tally(ids['oppose']),
                matchingIds=ids,scope='shortlist only, distinct threads, author independence unknown')


def execute(model,state,act,scores):
    ps = state['bank']['passages']
    name,a = act['name'],act['anchor']
    meta = {}
    if name=='read_source':
        keys = read_source(ps,act['id'])
    elif name=='search_keyword':
        keys,meta = search_keyword(ps,act['terms'])
    elif name in ('compare_markets','count_evidence'):
        keys = compare_markets(ps,scores)
        if name=='count_evidence':
            meta = count_evidence(model,ps,keys,act['claim'])
    elif name in ('search','inspect_thread'):
        keys = react.retrieve(state,dict(anchor=a,thread=act.get('id','none')),scores)
    else:
        raise ValueError('Unknown tool')
    eligible = [k for k in keys if ps[k]['market']!=ps[a]['market']
                and len(react.url_pair(ps,a,k))==2 and react.url_pair(ps,a,k) not in state['seen']]
    return dict(act,ids=eligible,returned=keys,summary=meta)
