"""Retrieve evidence for alternative answers within the original excerpt budget."""
import json
from itertools import zip_longest

from . import semantic as sem


def paired_pool(records, subject, axis):
    """Search both answer hypotheses and the question. Keep original passages for verification."""
    parts = sem.units(records)
    if not any(records[p['key']]['subject'] == subject for p in parts):
        return {}
    vectors = sem.embed([p['text'] for p in parts])
    question, topic, a, b = sem.embed([axis['decision'], subject, axis['optionA'], axis['optionB']])
    # Retain the baseline topic discount. Prefer passages specific to one
    # hypothesis over passages that match both through shared vocabulary.
    q = question - .55*topic
    scores = {
        'optionA': (.5*q + .5*(a - .55*topic) + .25*(a-b)) @ vectors.T,
        'optionB': (.5*q + .5*(b - .55*topic) + .25*(b-a)) @ vectors.T,
        'decision': q @ vectors.T,
    }
    return select_pairs(records, subject, parts, scores)


def expand(records, subject, axis, seeds):
    """Diversify beyond the initial question, alternating replies and original posts."""
    parts = sem.units(records)
    if not parts:
        return dict(seeds)
    vectors = sem.embed([p['text'] for p in parts])
    question, topic, a, b = sem.embed([axis['decision'], subject, axis['optionA'], axis['optionB']])
    affinity = (vectors @ question + vectors @ topic + vectors @ a + vectors @ b)/4
    pool = dict(seeds)
    chosen = [i for i,p in enumerate(parts) if f"{p['key']}.{p['comment']}" in pool]
    used = {records[p['id']]['url'] for p in pool.values()}
    markets = {}
    for p in pool.values():
        market = records[p['id']]['market']
        markets[market] = markets.get(market,0)+1
    while len(pool)<40:
        similarity = (vectors @ vectors[chosen].T).max(axis=1) if chosen else None
        candidates = []
        for i,p in enumerate(parts):
            row = records[p['key']]
            if (row['subject']!=subject or len(p['text'])<28 or row['url'] in used
                    or markets.get(row['market'],0)>=10):
                continue
            score = affinity[i] - .5*(similarity[i] if chosen else 0.)
            preferred = bool(p['comment']) == (len(pool)%2==0)
            candidates.append((preferred,score,-i))
        if not candidates:
            break
        _,score,neg_i = max(candidates)
        chosen.append(-neg_i)
        part = parts[-neg_i]
        key, reply = part['key'], part['comment']
        row = records[key]
        text = row['comments'][reply-1] if reply else row['text']
        pool[f'{key}.{reply}'] = dict(id=key,reply=reply,text=text[:240],
                                     score=round(float(score),4),probe='diversity')
        used.add(row['url'])
        markets[row['market']] = markets.get(row['market'],0)+1
    return pool


def rerank(records, subject, axis, infer):
    """Let the scout identify complementary evidence. Its only output is source IDs."""
    seeds = paired_pool(records, subject, axis)
    candidates = expand(records, subject, axis, seeds)
    return shortlist_pairs(records, subject, candidates, infer)


def followup_pool(records, subject, trial, infer):
    """Search the rejected draft's narrower question, without assuming its facts."""
    parts = sem.units(records)
    question = trial['selection']['question']
    vectors = sem.embed([p['text'] for p in parts])
    query, topic = sem.embed([question,subject])
    relevance = (query-.55*topic) @ vectors.T
    candidates = {side['id']:trial['pool'][side['id']] for side in
                  (trial['selection']['left'],trial['selection']['right'])}
    # Give discussion and main posts equal opportunities. Multiple replies
    # can enter the scout, but only one excerpt per URL reaches the drafter.
    ordered = [parts[i] for i in (-relevance).argsort()
               if records[parts[i]['key']]['subject']==subject and len(parts[i]['text'])>=28]
    posts = [p for p in ordered if not p['comment']]
    replies = [p for p in ordered if p['comment']]
    for pair in zip_longest(replies,posts):
        for part in pair:
            if len(candidates)>=40:
                return shortlist_pairs(records, subject, candidates, infer)
            if part is None:
                continue
            key, reply = part['key'], part['comment']
            row = records[key]
            text = row['comments'][reply-1] if reply else row['text']
            candidates.setdefault(f'{key}.{reply}',dict(id=key,reply=reply,text=text[:240],probe='followup'))
    return shortlist_pairs(records, subject, candidates, infer)


def shortlist_pairs(records, subject, candidates, infer):
    if not candidates:
        return {}
    key = dict(type='string',enum=list(candidates))
    schema = sem.object_schema(pairs=sem.array_schema(sem.object_schema(a=key,b=key),0,4))
    prompt = f"""Subject: {subject}. Find up to four pairs of sources, strongest first.
Each pair must use two different market prefixes. Look for two different, concrete
ways to solve the same specific problem. Prefer surprising workarounds, changed
constraints or consequential trade-offs a reader could use. Both examples must
explicitly describe an action or offer, not just ask for advice. Avoid unrelated
attributes, directories and minor variations. Only return IDs. Fewer pairs are fine.
{json.dumps({k:p['text'] for k,p in candidates.items()},ensure_ascii=False)}"""
    matches = infer('rerank',prompt,schema,limit=180)['pairs'] if len(candidates)>8 else []
    pool, counts, urls = {}, {}, set()
    def market(k):
        return records[candidates[k]['id']]['market']
    def url(k):
        return records[candidates[k]['id']]['url']
    def available(k):
        return url(k) not in urls and counts.get(market(k),0)<2
    def add(k):
        pool[k] = candidates[k]
        urls.add(url(k))
        counts[market(k)] = counts.get(market(k),0)+1
    for pair in matches:
        a,b = pair['a'],pair['b']
        if market(a)==market(b) or url(a)==url(b) or not (available(a) and available(b)):
            continue
        add(a)
        add(b)
    for k in candidates:
        if len(pool)>=8:
            break
        if available(k):
            add(k)
    return pool


def select_pairs(records, subject, parts, scores):
    """Take the best joint score across markets, reserving two slots for the question."""
    pool = {}
    urls = set()
    counts = {}
    candidates = {}
    for i, part in enumerate(parts):
        row = records[part['key']]
        if row['subject'] == subject and len(part['text']) >= 28:
            candidates[i] = row

    def shortlist(probe):
        # Two distinct URLs per market suffice because a partner can rule out
        # just one URL. Recompute after each choice, including parent/reply conflicts.
        seen = {}
        for i in sorted(candidates, key=lambda i: -scores[probe][i]):
            row = candidates[i]
            market, url = row['market'], row['url']
            links = seen.setdefault(market, set())
            if counts.get(market, 0) >= 2 or url in urls or url in links or len(links) >= 2:
                continue
            links.add(url)
            yield i

    def add(i, probe):
        part = parts[i]
        row = candidates[i]
        key, reply = part['key'], part['comment']
        text = row['comments'][reply-1] if reply else row['text']
        pool[f'{key}.{reply}'] = dict(id=key, reply=reply, text=text[:240],
                                     score=round(float(scores[probe][i]), 4), probe=probe)
        urls.add(row['url'])
        market = row['market']
        counts[market] = counts.get(market, 0) + 1

    answers = ('optionA', 'optionB')
    for left, right in (answers, answers, ('decision', 'decision'), answers):
        first, second = list(shortlist(left)), list(shortlist(right))
        pairs = ((i, j) for i in first for j in second
                 if candidates[i]['market'] != candidates[j]['market']
                 and candidates[i]['url'] != candidates[j]['url'])
        pair = max(pairs, key=lambda p: scores[left][p[0]] + scores[right][p[1]], default=None)
        if pair:
            add(pair[0], left)
            add(pair[1], right)
        else:
            # A sparse final market may still complement an earlier selection.
            for probe in (left, right):
                i = next(shortlist(probe), None)
                if i is not None:
                    add(i, probe)
    return pool
