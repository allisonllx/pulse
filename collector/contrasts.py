"""Compare decisions in a sample, requiring semantic and literal support for each side."""
from collections import defaultdict
from itertools import combinations
import re
import unicodedata

from . import semantic as sem
from .research_queries import MARKETS

# These are cross-topic retrieval probes, not market assignments. The second
# tuple element in each probe is embedded in the same space as the passages.
LENSES = [
    ('Getting in', 'How much planning does a visit take?', [
        ('waiting in line', 'I waited in a long queue for a place, even though I arrived early.'),
        ('arranging a visit in advance', 'Reservations are required or you must pre-order before visiting.'),
        ('ordering for pickup', 'I ordered online and picked it up from a home business.')]),
    ('Getting there', 'What makes a trip feel easy to reach?', [
        ('going without a car', 'People without a car can walk from the subway station.'),
        ('travel time from the city', 'The journey takes a few hours from the city by road.')]),
    ('Value', 'What else could the same budget buy?', [
        ('saving money', 'I recommend this cheap accommodation when your budget is tight.'),
        ('switching to a hotel', 'At that price I would rather stay in a regular hotel.')]),
    ('Production', 'Which part of bringing a story to market is on offer?', [
        ('filming a production', 'This studio offers locations and sets for shooting and filming the story.'),
        ('licensing a catalogue', 'We license content to streaming platforms and distribution partners.'),
        ('training creators', 'A programme teaches media professionals how to produce their own films.')]),
]

# Narrow evidence checks. Scores alone confuse e.g. looking for a cheap room
# with recommending a hotel instead. Never infer an alternative from silence.
ANCHORS = [
    r'wait(?:ed|ing)? (?:was |for )?(?:around |about )?\d+ min|long (?:line|queue)|長蛇の列|行列に並|긴 줄',
    r'pre[- ]?order|reservations? (?:are )?required|予約制|예약제|ต้องจอง|wajib reservasi',
    r'order online.{0,40}pick.{0,6}up|click.and.collect|店頭受取|매장 픽업|pesan online.{0,35}ambil',
    r'without a car|no car (?:needed|required)|車なし|뚜벅이|차도 장비도 필요 없|tanpa mobil|ไม่ต้องมีรถ',
    r'\d+(?:\s*[-–]\s*\d+)?\s*(?:hours? from|jam dari|시간 거리)|から(?:車で)?約?\d+時間|รถ.{0,8}\d+ ชั่วโมง',
    r'cheap(?:est)? (?:legal )?accommodations?|budget accommodation|budget[- ]friendly|安く泊まる|予算優先|저렴한 숙소|penginapan murah',
    r'(?:rather|instead).{0,26}(?:regular |business )?hotel|普通に?の?ホテル泊まれ|普通にホテル泊まれ|ビジホ泊まれ|なら.{0,10}ホテル泊まる|mending.{0,10}hotel',
    r'filming (?:location|studio)|撮影(?:場所|スタジオ)|촬영(?:장| 스튜디오)|lokasi syuting',
    r'licens(?:e |ing )(?:vertical|content|shows|partnerships|rights)|配信権|판권|hak distribusi',
    r'train(?:ing)? (?:media|creators|professionals)|育成プログラム|크리에이터 양성|pelatihan kreator',
]

MIN_SIMILARITY = .32


def measurement(option, text):
    """Only include quantities bound to their unit in the same passage."""
    patterns = {
        0: (r'wait(?:ed|ing)? (?:was |for )?(?:around |about )?(\d+) min', 'min wait'),
        4: (r'(\d+(?:\s*[-–]\s*\d+)?)\s*(?:hours? from|jam dari|시간 거리|時間)', 'h travel'),
        8: (r'(more than |over )?(\d+) (platforms)', 'platforms'),
    }
    if option in patterns:
        pattern, unit = patterns[option]
        match = re.search(pattern, text, re.I)
        if match:
            if option == 8:
                return ('over ' if match[1] else '') + match[2] + ' ' + unit
            return match[1] + ' ' + unit
    return ''


def collect(records):
    """Keep per-thread votes and trace each match to its original snippet or reply."""
    parts = sem.units(records)
    if not parts:
        return {}
    probes = [q for _,_,options in LENSES for _,q in options]
    scores = sem.embed(probes) @ sem.embed([part['text'] for part in parts]).T
    votes = defaultdict(dict)
    for j, part in enumerate(parts):
        row = records[part['key']]
        n = part['comment']
        raw = row['comments'][n-1] if n else row['text']
        text = unicodedata.normalize('NFKC', raw)
        for i, pattern in enumerate(ANCHORS):
            score = float(scores[i,j])
            if score < MIN_SIMILARITY:
                continue
            anchor = re.search(pattern, text, flags=re.I)
            if not anchor or re.search(r"\b(?:never|no|not|avoid|don't|isn't|wasn't|can't|cannot)\b.{0,25}$",
                                       text[:anchor.start()], re.I):
                continue
            key = (row['subject'], i, row['market'])
            vote = votes[key].setdefault(row['url'], dict(key=part['key'], matches=[]))
            vote['matches'].append(dict(comment=n, anchor=anchor.group(), score=round(score,3),
                                        measure=measurement(i, text)))
    return votes


def distinct(records, votes):
    """Do not count syndication, even when URLs differ."""
    seen = set()
    for vote in votes.values():
        title = re.sub(r'\W+', '', records[vote['key']]['text'].lower())[:80]
        if title and title not in seen:
            yield vote
            seen.add(title)


def rank_pairs(records, votes):
    """Rank observed alternatives, prefer repeat support and comparable platforms."""
    offset = 0
    findings = []
    for label, question, options in LENSES:
        candidates = defaultdict(list)
        labels = dict(enumerate((name for name,_ in options), offset))
        offset += len(options)
        for (subject,i,market), by_url in votes.items():
            if i not in labels:
                continue
            kept = list(distinct(records, by_url))
            if kept:
                candidates[subject].append((i, market, kept))
        for subject, choices in candidates.items():
            ranked = []
            for (i, a, left), (j, b, right) in combinations(choices,2):
                if i == j or a == b:
                    continue
                sides = []
                for option, market, group in [(i,a,left),(j,b,right)]:
                    refs = []
                    for hit in group:
                        row = records[hit['key']]
                        replies = sum(m['comment']>0 for m in hit['matches'])
                        measure = next((m['measure'] for m in hit['matches'] if m['measure']), '')
                        refs.append(dict(market=market,index=row['index'],url=row['url'], measure=measure,
                                         replies=replies, sample=len(row['comments']) if replies else 0))
                    sides.append(dict(fact=labels[option], refs=refs))
                if (len(list(distinct(records,dict(enumerate(left+right))))) < len(left+right)
                        or {r['url'] for r in sides[0]['refs']} & {r['url'] for r in sides[1]['refs']}):
                    continue
                platforms = [{records[h['key']]['source'] for h in side} for side in (left,right)]
                shared = sorted(platforms[0] & platforms[1])
                strength = sum(max(m['score'] for h in side for m in h['matches']) for side in (left,right))
                rank = (min(len(left),len(right)), len(shared), min(5,len(left)+len(right)), strength)
                # Search both markets for the other framing, including within a single thread.
                counter = []
                for option, market in [(i,b),(j,a)]:
                    other = votes.get((subject,option,market), {})
                    for hit in distinct(records, other):
                        row = records[hit['key']]
                        counter.append(dict(market=market,index=row['index'],url=row['url'],fact=labels[option]))
                        break
                ranked.append((rank,dict(subject=subject, question=question, lens=label,
                                         sides=sides, counter=counter, shared=shared)))
            if ranked:
                findings.append(max(ranked,key=lambda pair:pair[0])[1])
    return findings


def summarize(side):
    """Realize only observed quantities, never substitute a source count for people."""
    refs = side['refs']
    place = MARKETS[refs[0]['market']][0]
    count = len(refs)
    samples = [r for r in refs if r['replies']]
    measures = list(dict.fromkeys(r['measure'] for r in refs if r['measure']))
    if len(samples) == count == 1:
        n = samples[0]['replies']
        size = samples[0]['sample']
        actor = f'{n} of {size} sampled replies' if n > 1 else 'One sampled reply'
        phrase = f'{actor} on a post about {place} ' + ('mention' if n > 1 else 'mentions')
    elif count == 1:
        phrase = f'One source about {place} mentions'
    else:
        phrase = f'{count} sources about {place} mention'
    details = ' (' + ' and '.join(measures) + ')' if measures else ''
    return f"{phrase} {side['fact']}{details}."


def compare(records, votes):
    findings = rank_pairs(records, votes)
    for finding in findings:
        finding['reading'] = ' '.join(summarize(s) for s in finding['sides'])
        finding['removals'] = []
        for side in finding['sides']:
            if len(side['refs']) != 1:
                continue
            ref = side['refs'][0]
            rest = {key:{url:v for url,v in matches.items() if url != ref['url']}
                    for key,matches in votes.items()}
            alternative = next((f for f in rank_pairs(records, rest)
                                if f['subject']==finding['subject'] and f['lens']==finding['lens']),None)
            finding['removals'].append(dict(market=ref['market'],
                alternative=alternative['sides'] if alternative else []))
    return findings
