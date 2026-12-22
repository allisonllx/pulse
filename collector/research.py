"""Run a Monid-only market comparison or rebuild it offline from the private cache."""
import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .monid import Monid, SOCIAL, WEB, save
from .research_evidence import ANGLES, SUBJECTS, THEMES, comment_counts, evidence, matches
from .research_queries import MARKETS, TOPICS, queries

ROOT = Path('.worldview/monid')
PUBLIC = Path('public/data/research')

# Glosses describe individual matched words, not a translation of the entire post.
GLOSSES = {
    '八女': 'Yame', '宇治': 'Uji', '甘さ': 'sweetness', 'パフェ': 'parfait', '点て': 'whisking',
    '맷돌': 'millstone', '단맛': 'sweetness', '보성': 'Boseong', '치즈': 'cheese', 'หวาน': 'sweet',
    '配信': 'distribution', '制作': 'production', '出演': 'appearance', '無料': 'free',
    '제작': 'production', '지원 사업': 'support program', '플랫폼': 'platform',
    '서울시': 'Seoul city', '시정': 'city administration', '배우': 'actor',
    '貸切': 'exclusive use', '温泉': 'hot spring', '個室': 'private room', '仮眠': 'nap',
    '時間利用': 'hourly use', '大浴場': 'communal bath', '샤워': 'shower', '바비큐': 'barbecue',
    '불멍': 'watching a fire', 'วิว': 'view', 'ส่วนตัว': 'private', 'gunung': 'mountain',
    'kamar mandi': 'bathroom', 'pemandangan': 'scenery', 'hutan': 'forest',
}


def contrast(groups, theme, refs):
    """Surface concrete examples, keeping market-specific language attached to its source."""
    terms = {}
    for code, ids in refs.items():
        terms[code] = {}
        for j in ids:
            word = groups[code]['items'][j]['themes'][theme].lower()
            terms[code].setdefault(GLOSSES.get(word, word), j)
    frequency = Counter(term for words in terms.values() for term in words)
    examples = []
    for code, words in terms.items():
        # Prefer a distinctive term and then one shared across markets.
        ranked = sorted(words, key=lambda word: frequency[word])
        for word in dict.fromkeys([ranked[0], ranked[-1]]):
            examples.append(dict(market=code, word=word, index=words[word]))
    return examples


def select_threads(groups, limit, offset=0):
    """Spread the bounded sample across markets and platforms before repeating."""
    sources = Counter()
    picked = set()
    ordered = list(groups.values())
    offset %= len(ordered)
    for _ in range(limit):
        for group in ordered[offset:] + ordered[:offset]:
            options = [item for item in group['items'] if item['source'] in SOCIAL
                       and item['basis'] != 'multiple places' and item['url'] not in picked]
            if not options:
                continue
            chosen = min(options, key=lambda i: (
                i['subject'] not in matches(i['title'], SUBJECTS),
                sources[i['source']], SOCIAL.index(i['source'])))
            picked.add(chosen['url'])
            sources[chosen['source']] += 1
            yield chosen
            if len(picked) == limit:
                return


def comparisons(topic, groups):
    comparisons = []
    for terms in TOPICS[topic][1]:
        for theme in THEMES[topic]:
            by_market = {}
            for code, group in groups.items():
                # Indexes are stable in the published report and point to the original sources.
                ids = [j for j, item in enumerate(group['items'])
                       if item['subject'] == terms[0] and theme in item['themes']
                       and item['basis'] != 'multiple places']
                if ids:
                    by_market[code] = ids
            if by_market:
                comparisons.append(dict(subject=terms[0], theme=theme, references=by_market,
                                        examples=contrast(groups, theme, by_market)))
    return sorted(comparisons, key=lambda c: -len(c['references']))


def leads(groups):
    """Pair headline evidence across markets, keeping each source one click away."""
    result = []
    for subject, (question, rules) in ANGLES.items():
        findings = []
        for code, group in groups.items():
            for index, item in enumerate(group['items']):
                if item['subject'] != subject or item['basis'] == 'multiple places':
                    continue
                labels = matches(item['title'], rules)
                if labels:
                    findings.append(dict(market=code, label=labels[0], index=index))
                    break
        if len(findings) > 1:
            result.append(dict(question=question, subject=subject, examples=findings))
    return result


def research(api, topic, markets, comments=3, native=False, progress=None):
    if not 0 <= comments <= 20:
        raise ValueError('Choose 0–20 comment threads.')
    if topic not in TOPICS or not markets or not set(markets) <= MARKETS.keys():
        raise ValueError('Unsupported topic or market.')
    groups = {code: dict(name=MARKETS[code][0], items=[], searches=[]) for code in dict.fromkeys(markets)}
    seen = {code: set() for code in groups}
    controls = {}
    dates = []
    jobs = list(queries(topic, groups))
    for q in jobs:
        group = groups[q.market]
        direct = native and q.source in ('tiktok', 'reddit', 'youtube')
        if direct:
            body = {'query': q.term, 'limit': 10}
            if q.source != 'youtube':
                body['postedWithin'] = 'this-month'
            result = api.fetch(f'/free/{q.source}/search', body)
        else:
            result = api.fetch(WEB, q.web())
        rows = result.get('rows', [])
        added = 0
        if result.get('fetched'):
            dates.append(result['fetched'])
        if q.source == 'control':
            if rows:
                controls.setdefault(q.subject, {})[q.market] = {a['url'] for a in rows if a.get('url')}
        else:
            for row in rows:
                item = evidence(topic, q, row)
                if item and item['url'] not in seen[q.market]:
                    seen[q.market].add(item['url'])
                    item['search'] = len(group['searches'])
                    group['items'].append(item)
                    added += 1
        group['searches'].append(dict(term=q.term, source=q.source, language=q.language,
                                      method='social' if direct else 'index', subject=q.subject,
                                      status=result['status'], returned=len(rows), added=added))
        if progress:
            progress(q.market, q.source, result['status'])
    # A page appearing in two searches must not become two independent local examples.
    shared = Counter(url for urls in seen.values() for url in urls)
    for group in groups.values():
        for item in group['items']:
            if shared[item['url']] > 1:
                item['basis'] = 'multiple places'
    for item in select_threads(groups, comments, 2 * list(TOPICS).index(topic)):
        source = item['source']
        field = 'post' if source in ('reddit', 'instagram') else 'video'
        response = api.fetch(f'/free/{source}/comments', {field: item['url'], 'limit': 20})
        if response.get('fetched'):
            dates.append(response['fetched'])
        item['comments'] = dict(status=response['status'], **comment_counts(response.get('rows', [])))
        if progress:
            progress(source, 'comments', response['status'])
    overlaps = []
    for subject, results in controls.items():
        if len(results) >= 2:
            overlaps.append(dict(subject=subject, markets=list(results),
                                 common=len(set.intersection(*results.values())),
                                 unique=len(set.union(*results.values()))))
    unavailable = sum(s['status'] not in ('ok', 'empty') for g in groups.values() for s in g['searches'])
    return dict(version=1, topic=topic, label=TOPICS[topic][0], markets=groups,
                earliest=min(dates, default=None), latest=max(dates, default=None),
                comparisons=comparisons(topic, groups), leads=leads(groups),
                controls=overlaps, unavailable=unavailable)


def publish(report, directory=PUBLIC):
    if not any(group['items'] for group in report['markets'].values()):
        raise ValueError('No local evidence. Previous report preserved.')
    if report['unavailable']:
        raise ValueError('Incomplete discovery. Retry with the same batch. Previous report preserved.')
    save(directory / (report['topic'] + '.json'), report)


def today():
    return datetime.now(timezone(timedelta(hours=8))).date().isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic', choices=[*TOPICS, 'all'])
    parser.add_argument('--markets', nargs='+', choices=MARKETS, default=list(MARKETS))
    parser.add_argument('--batch', type=lambda s: datetime.strptime(s, '%Y-%m-%d').date().isoformat(), default=today())
    parser.add_argument('--comments', type=int, default=3, help='Thread cap per topic, 0 to 20')
    parser.add_argument('--native', action='store_true', help='Use direct Reddit, TikTok and YouTube search instead of indexed discovery')
    parser.add_argument('--offline', action='store_true')
    parser.add_argument('--output', type=Path, default=PUBLIC)
    args = parser.parse_args()
    api = Monid(ROOT / args.batch, offline=args.offline)
    try:
        for topic in TOPICS if args.topic == 'all' else [args.topic]:
            report = research(api, topic, args.markets, args.comments, args.native, print)
            publish(report, args.output)
            print(topic, 'published. New Monid runs so far', api.calls)
    finally:
        api.client.close()


if __name__ == '__main__':
    main()
