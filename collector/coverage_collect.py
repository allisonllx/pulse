"""Isolated expansion sample. Uses only the existing zero-price Monid client."""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from html import unescape
import json
from pathlib import Path
from time import sleep

from . import holdout, research as rs, semantic, retrieval_holdout as trial
from .coverage_quality import Dedup, ROOT, url_key
from .monid import Monid, WEB, SOCIAL, save
from .research_queries import MARKETS, Query
from .research_evidence import clean, evidence

CONFIG = Path('config/coverage/expansion.json')
CACHE = ROOT/'monid'


def baseline(config):
    raw = {}
    for topic in config['topics']:
        folder = rs.PUBLIC if topic in holdout.TOPICS else trial.WORK/'reports'
        report = json.loads((folder/(topic+'.json')).read_text())
        raw[topic] = semantic.observations(report,config['batch'])
    return raw


def searches(config):
    for market,(name,lang,place) in MARKETS.items():
        for topic in config['topics']:
            terms, = rs.TOPICS[topic][1]
            term = terms[list(MARKETS).index(market)]
            for intent,templates in config['intents'].items():
                query = templates[market].format(term=term,place=place)
                yield topic,intent,Query(market,terms[0],'web',query,lang)


def requests(config,social=False):
    target = json.loads(CONFIG.with_name('social.json').read_text()) if social else None
    for topic,intent,q in searches(config):
        params = q.web()
        if target:
            if intent!=target['intent']:
                continue
            params['include_domains'] = target['domains']
        yield topic,intent,q,params


def prefetch(config, social=False):
    """Spread starts over the free tier's 30/minute budget. Resume cache misses only."""
    offline = Monid(CACHE,offline=True)
    try:
        jobs = [p for *_,p in requests(config,social) if offline.fetch(WEB,p)['status']=='uncached']
    finally:
        offline.client.close()
    if not jobs:
        return
    api = Monid(CACHE)
    try:
        first = api.fetch(WEB,jobs[0])
        if first['status'] not in ('ok','empty'):
            raise RuntimeError(first['status'])
        with ThreadPoolExecutor(max_workers=5) as workers:
            futures = []
            for job in jobs[1:]:
                sleep(2.2)
                if api.paused:
                    break
                for future in futures:
                    if future.done():
                        future.result()
                futures.append(workers.submit(api.fetch,WEB,job))
                if len(futures)%15==0:
                    print('Searches submitted',len(futures)+1,flush=True)
            print(Counter(f.result()['status'] for f in futures), 'plus first', first['status'])
    finally:
        api.client.close()


def read_results(config,social=False):
    """Replay only complete searches. Use the original topic and geographic checks."""
    api = Monid(CACHE,offline=True)
    candidates = {}
    locations = defaultdict(set)
    stats = Counter()
    try:
        for topic,intent,q,params in requests(config,social):
            response = api.fetch(WEB,params)
            if response['status'] not in ('ok','empty'):
                raise ValueError(f'Missing cached search for {q.term}')
            stats['searches'] += 1
            for row in response['rows']:
                stats['hits'] += 1
                item = evidence(topic,q,row)
                if not item or item['basis']=='multiple places' or (social and item['source'] not in SOCIAL):
                    continue
                stats['qualifiedHits'] += 1
                url = url_key(item['url'])
                locations[url].add(q.market)
                key = (topic,q.market,url)
                if key in candidates:
                    candidates[key]['intents'].add(intent)
                    continue
                title = clean(unescape(item['title']))
                excerpt = clean(unescape(row.get('snippet') or row.get('text') or ''))
                text = excerpt if excerpt.startswith(title) else title+' '+excerpt
                candidates[key] = dict(market=q.market,subject=q.subject,source=item['source'],
                                       text=text.strip()[:460],url=item['url'],comments=[],
                                       intents={intent},basis=item['basis'])
    finally:
        api.client.close()
    rows = {}
    for (topic,market,url),r in candidates.items():
        if len(locations[url])!=1:
            stats['ambiguous'] += 1
            continue
        r['intents'] = sorted(r['intents'])
        prefix = 'social-' if social else ''
        rows[f'{topic}-{market}-{prefix}{len(rows)}'] = r
    stats['distinctCandidates'] = len(rows)
    return rows,stats


def split_sample(raw,candidates):
    dedup = Dedup()
    base = {t+'-'+k:p for t,rs in raw.items() for k,v in rs.items() if (p:=dedup.accept(v))}
    dropped = dedup.dropped.copy()
    new = {k:p for k,v in candidates.items() if (p:=dedup.accept(v))}
    return base,new,dropped,dedup.dropped-dropped


def threads(rows,limit):
    used = Counter()
    for key,row in sorted(rows.items(), key=lambda item: SOCIAL.index(item[1]['source'])
                           if item[1]['source'] in SOCIAL else len(SOCIAL)):
        cell = (row['market'],row['subject'])
        if row['source'] in SOCIAL and used[cell]<limit:
            used[cell] += 1
            yield key


def fetch_comments(rows,keys,live):
    """Only request threads on net-new links, with the pilot's 20-reply limit."""
    api = Monid(CACHE,offline=not live)
    def request(key):
        row = rows[key]
        site = row['source']
        field = 'post' if site in ('reddit','instagram') else 'video'
        result = api.fetch(f'/free/{site}/comments',{field:row['url'],'limit':20})
        if result['status'] not in ('ok','empty'):
            raise RuntimeError(f"Comment lookup for {key}: {result['status']}")
        row['comments'] = [clean(c['text'])[:180] for c in result.get('rows',[]) if clean(c.get('text'))]
        return result['status']
    try:
        with ThreadPoolExecutor(max_workers=3) as pool:
            return Counter(pool.map(request,keys))
    finally:
        api.client.close()


def collect(config,live=False,social=False):
    raw = baseline(config)
    original = ROOT/'baseline.json'
    if original.exists() and json.loads(original.read_text())!=raw:
        raise ValueError('Baseline changed since the audit')
    save(original,raw)
    if live:
        prefetch(config,social)
    candidates,stats = read_results(config,social)
    arm = 'social' if social else 'extra'
    if social:
        first = json.loads((ROOT/'sample.json').read_text())
        raw = dict(raw, **{'web-expansion':first['extra']})
    _,new,_,_ = split_sample(raw,candidates)
    settings = json.loads(CONFIG.with_name('social.json').read_text()) if social else config
    keys = list(threads(new,settings['commentsPerCell']))
    stats['commentCalls'] = len(keys)
    print('Search audit',dict(stats), 'novel',len(new),flush=True)
    statuses = fetch_comments(candidates,keys,live)
    stats.update({'threads_'+k:v for k,v in statuses.items()})
    stats['rawReplies'] = sum(len(row['comments']) for row in candidates.values())
    base,extra,removed,blocked = split_sample(raw,candidates)
    print('Retained',len(extra),'threads and',sum(len(x['comments']) for x in extra.values()),'replies')
    if social:
        first.update(social=extra,socialStats=stats,socialRemoved=blocked)
        save(ROOT/'sample.json',first)
    else:
        save(ROOT/'sample.json',dict(stats=stats,baselineRemoved=removed,expandedRemoved=blocked,
                                    baseline=base,extra=extra))
