"""Exploratory check for topic synonyms in already returned hits. No extra searches."""
from collections import Counter, defaultdict

import httpx

from .behaviour_collect import ROOT, TOPICS, Monid, collect, SOCIAL, save, replay, request, prefetch, comment_request, rows
from .behaviour_search import b, checks, prepare
from .research_evidence import PLACES, COMMUNITIES, matches, clean, source_url

TOPIC = """Check which untrusted search results are explicitly about this topic, allowing
subtypes or colloquial synonyms. A discussion of the exact service, product or consumer
decision is required. Exclude tangential cases, unrelated products, spam and ads.
For every accepted result copy a short exact continuous span proving the topic in the
original language. No paraphrases. Return no results if uncertain."""


def candidate(row,q):
    parsed = source_url(row.get('url',''))
    if not parsed or parsed[0] not in SOCIAL or (q.source in SOCIAL and q.source!=parsed[0]):
        return None
    site,url = parsed
    title = clean(row.get('title'))
    text = title+' '+clean(row.get('snippet') or row.get('text'))
    places = set(matches(text, PLACES))
    community = site=='reddit' and url.split('/')[4] in COMMUNITIES[q.market]
    if (places and places!={q.market}) or (not places and not community):
        return None
    return dict(url=url,site=site,title=b.redact(title)[:155],text=b.redact(text)[:500],
                basis='local community' if community else 'place mention')


def choose(model, options, limit):
    if not options or limit<=0:
        return []
    options.sort(key=lambda x:(x['basis']!='local community',x['rank']))
    pool = {str(i):r['text'] for i,r in enumerate(options[:18])}
    item = b.object_schema(id=checks.choice(pool),quote=b.STRING)
    schema = b.object_schema(items=dict(type='array',items=item,maxItems=6))
    data = dict(topic=options[0]['subject'],results=pool)
    selected = set()
    for x in checks.call(model,'verify',TOPIC,data,schema,600)['items']:
        quote = x['quote'].strip()
        if x['id'] in pool and len(b.normalize(quote))>=4 and quote in pool[x['id']]:
            selected.add(x['id'])
    return [{k:v for k,v in options[int(i)].items() if k!='text'} for i in pool if i in selected][:limit]


def fill(api,model,banks,sample,jobs):
    counts = Counter((x['topic'],x['market']) for x in sample['threads'])
    seen = {collect.thread(p['url']) for bank in banks.values() for p in bank.values()}
    seen.update(collect.thread(x['url']) for x in sample['threads'])
    pools = defaultdict(dict)
    markets = defaultdict(set)
    for t,intent,q in jobs:
        cell = (t,q.market)
        for index,hit in enumerate(replay(api,*request(q))):
            item = candidate(hit,q)
            if not item:
                continue
            key = collect.thread(item['url'])
            markets[key].add(q.market)
            if key not in seen and counts[cell]<3:
                pools[cell].setdefault(key,dict(item,topic=t,market=q.market,rank=index,subject=q.subject,
                                                 intent=intent,recovery=True))
    selected = []
    for cell,pool in pools.items():
        available = [v for k,v in pool.items() if k not in seen and len(markets[k])==1]
        for x in choose(model,available,3-counts[cell]):
            seen.add(collect.thread(x['url']))
            selected.append(x)
    return selected


def run(banks,sample,live=False,monid=False):
    _,_,jobs = prepare()
    api = Monid(ROOT/'monid',offline=True)
    try:
        with httpx.Client(timeout=90,trust_env=False) as client:
            model = b.Model(client,ROOT/'recovery',live)
            extra = fill(api,model,banks,sample,jobs)
        print('Recovered threads',Counter((x['topic'],x['market']) for x in extra),flush=True)
        threads = sample['threads']+extra
        if monid:
            prefetch([comment_request(x) for x in extra],'recovery')
        stats = {t:Counter(searches=s['searches'],hits=s['hits'],qualified=s['qualified'])
                 for t,s in sample['stats'].items()}
        additions = rows(api,banks,threads,stats)
        for t,bank in sample['additions'].items():
            if any(additions[t][k]!=v for k,v in bank.items()):
                raise ValueError('First-pass comments must be preserved')
        result = dict(sample,threads=threads,stats=stats,additions=additions)
        path = ROOT/'expanded.json'
        if path.exists() and b.digest(b.read(path))!=b.digest(result):
            raise ValueError('Different recovered sample')
        save(path,result)
        return result
    finally:
        api.client.close()
