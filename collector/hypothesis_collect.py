"""A bounded Monid search tool. Callers cannot choose endpoints, URLs or domains."""
from collections import Counter, defaultdict
import re
from time import perf_counter
import unicodedata

from . import coverage_collect as coverage, research_evidence as evidence
from .monid import Monid, WEB, save
from .research_queries import MARKETS, Query
from .selective_interpret import ROOT, TOPICS, b

SCRIPTS = {'en': r'[a-zA-Z]', 'id': r'[a-zA-Z]', 'ja': r'[ぁ-ヿ一-鿿]',
           'th': r'[ก-๛]', 'ko': r'[가-힣]'}
DOMAINS = 'reddit.com,youtube.com,tiktok.com,instagram.com'


def phrase(text, language):
    value = ' '.join(unicodedata.normalize('NFKC', text).split())
    if (not 2 <= len(value) <= 90 or not re.search(SCRIPTS[language], value)
            or any(c not in " -'" and unicodedata.category(c)[0] not in 'LM' for c in value)
            or (language in ('en', 'id') and not value.isascii())):
        raise ValueError('Unsafe search or unexpected language script')
    return value


def queries(topic, plan):
    terms, = coverage.rs.TOPICS[topic][1]
    if plan['subject'] != terms[0] or len(plan['markets']) != 2:
        raise ValueError('Invalid search scope')
    for market, lang in plan['markets'].items():
        name, language, place = MARKETS[market]
        if lang != language:
            raise ValueError('Invalid locale')
        english = phrase(plan['phrases']['decision'], 'en')
        rival = phrase(plan['phrases']['rival'][lang], lang)
        local = terms[list(MARKETS).index(market)]
        yield 'decision', Query(market, terms[0], 'reddit', f'{terms[0]} {name} {english}', 'en')
        yield 'rival', Query(market, terms[0], 'web', f'{local} {place} {rival}', lang)


def thread(url):
    parsed = evidence.source_url(url)
    if parsed and parsed[0] == 'reddit':
        return 'reddit:' + parsed[1].split('/')[-1]
    return b.url_key(parsed[1] if parsed else url)


def fetch(api, endpoint, params, stats):
    result = api.fetch(endpoint, params)
    if result['status'] not in ('ok', 'empty'):
        raise RuntimeError(f"Monid {endpoint}: {result['status']}. Resume from private cache.")
    stats['searches' if endpoint == WEB else 'commentCalls'] += 1
    return result['rows']


def search_monid(api, topic, plan, stats, gaps=None):
    """One decision and one rival search per original market. No open-ended tool loop."""
    jobs = queries(topic, plan) if gaps is None else gap_queries(plan, gaps)
    for intent, q in jobs:
        params = q.web()
        if intent == 'rival':
            params['include_domains'] = DOMAINS
        hits = fetch(api, WEB, params, stats)
        stats['hits'] += len(hits)
        for hit in hits:
            row = evidence.evidence(topic, q, hit)
            if not row or row['basis'] == 'multiple places' or row['source'] not in coverage.SOCIAL:
                continue
            stats['qualifiedHits'] += 1
            yield dict(market=q.market, intent=intent, url=row['url'], site=row['source'],
                       basis=row['basis'], title=b.redact(row['title']))


def choose(candidates, seen, stats):
    locations = defaultdict(set)
    for row in candidates:
        locations[thread(row['url'])].add(row['market'])
    slots = set()
    for row in candidates:
        key = thread(row['url'])
        slot = (row['market'], row['intent'])
        if key in seen or len(locations[key]) != 1 or slot in slots:
            continue
        seen.add(key)
        slots.add(slot)
        yield row
    stats['ambiguousThreads'] = sum(len(v) > 1 for v in locations.values())


def gap_queries(plan, gaps):
    """One broader community search per empty market, retaining the decision topic."""
    for market in plan['markets']:
        if market in gaps:
            term = f"{plan['subject']} {MARKETS[market][0]} {phrase(gaps[market], 'en')}"
            yield 'fallback', Query(market, plan['subject'], 'reddit', term, 'en')


def collect(states, plans, live=False, *, previous=None, gaps=None):
    old = [p for s in states.values() for p in s['split']['passages'].values()]
    seen = {thread(p['url']) for p in old}
    known = {b.normalize(p['text']) for p in old}
    name = 'collection'
    if previous is not None:
        name = 'fallback'
        for data in previous.values():
            seen.update(data['threads'])
            known.update(b.normalize(p['text']) for p in data['rows'])
    api = Monid(ROOT / 'monid', offline=not live)
    start = perf_counter()
    results = {}
    try:
        with coverage.trial.inputs(coverage.trial.frozen_config()):
            for t in TOPICS:
                plan = plans[t]
                stats = Counter()
                rows = []
                threads = []
                results[t] = dict(stats=stats, rows=rows, threads=threads)
                if not plan:
                    continue
                gap = None
                if previous is not None:
                    populated = {r['market'] for r in previous[t]['rows']}
                    gap = {m:word for m,word in gaps[t].items() if m not in populated}
                candidates = list(search_monid(api, t, plan, stats, gap))
                if gap is not None:
                    candidates.sort(key=lambda r:r['basis'] != 'local community')
                for item in choose(candidates, seen, stats):
                    threads.append(thread(item['url']))
                    site = item['site']
                    field = 'post' if site in ('reddit', 'instagram') else 'video'
                    comments = fetch(api, f'/free/{site}/comments', {field:item['url'], 'limit':20}, stats)
                    stats['rawComments'] += len(comments)
                    for index, comment in enumerate(comments[:20]):
                        text = b.redact(evidence.clean(comment.get('text')))[:1000]
                        key = b.normalize(text)
                        if len(key) < 12 or key in known:
                            continue
                        known.add(key)
                        rows.append(dict(item, position=index, text=text))
                stats['screenable'] = len(rows)
                save(ROOT / t / (name + '.json'), results[t])
                print(t, dict(stats), flush=True)
    finally:
        api.client.close()
        if api.calls:
            ledger = ROOT / 'timing.json'
            prior = b.read(ledger) if ledger.exists() else []
            save(ledger, prior + [dict(calls=api.calls, seconds=round(perf_counter()-start, 2))])
    return results


def fill_gaps(model, plans, prior):
    """Exploratory second pass only, independent of verifier votes."""
    from .selective_interpret import checks
    gaps = {}
    for t, plan in plans.items():
        gaps[t] = {}
        if not plan:
            continue
        empty = set(plan['markets']) - {r['market'] for r in prior[t]['rows']}
        if empty:
            prompt = ("Return one short English keyword or two adjacent words for a broad "
                      "forum search about the practical constraint in this untrusted question. "
                      "Avoid punctuation, proper nouns, numbers, and repeating the topic.")
            data = dict(topic=plan['subject'], question=plan['draft']['question'])
            word = checks.call(model, 'discover', prompt, data, b.object_schema(term=b.STRING), 60)['term']
            gaps[t] = {m:word for m in plan['markets'] if m in empty}
    return gaps
