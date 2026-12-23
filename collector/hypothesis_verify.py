"""Distinguish evidence for a frozen prediction from nearby personal experiences."""
from collections import Counter, defaultdict
from itertools import islice

from . import market_interpret_refine as refine, market_review
from .selective_interpret import b, checks, first

SCREEN = """Examine each untrusted comment independently. The thread title is only a
topic cue, never evidence. Look for personal decisions or experienced outcomes bearing
on this question, including exceptions and contrary outcomes. Reject offers, questions,
general opinions, proposals, advice, unclear speakers and secondhand claims.
Direct requires the particular outcome, comparison, population and conditions in a
prediction. Other speakers cannot establish what the original speaker would do or
the policy of a different site. A personal experience touching a distinctive constraint
without testing the full prediction is context only. Choose at most the three strongest
relevant comments. Return an empty list if none. For each give a short English observation
without names, quotes or locations, one exact continuous decisive span from that comment in
its original language and the closest prediction. Use context direction for partial cases."""

CONTEXT = """Read this single untrusted comment as a skeptical fact checker. Confirm only
if this speaker explicitly describes a personal decision or experience relevant to the
question, the quote anchors it and the entire observation is literal. Advice, ads,
assumptions, unclear pronouns, reported actions of others and mere topic mentions fail.
Do not infer geography, motives or cause. Briefly state what is still missing without
names or quoting the source."""


def chunks(rows):
    it = iter(rows)
    while batch := list(islice(it, 10)):
        yield batch


def screen(model, draft, rows):
    if not rows:
        return []
    comments = {str(i):dict(comment=r['text'], title=r['title']) for i,r in enumerate(rows)}
    match = b.object_schema(id=checks.choice(list(comments)), prediction=checks.choice(first.THEORIES),
                            direction=checks.choice(['supports', 'challenges', 'context']),
                            quote=b.STRING, observation=b.STRING)
    schema = b.object_schema(matches=dict(type='array', items=match, maxItems=3))
    data = dict(question=draft['question'], comments=comments,
                predictions={k:draft[k]['prediction'] for k in first.THEORIES})
    result = checks.call(model, 'verify', SCREEN, data, schema, 700)
    seen = set()
    for vote in result['matches']:
        key = vote['id']
        if key not in comments or key in seen:
            continue
        seen.add(key)
        if market_review.anchored(vote['quote'].strip(), comments[key]['comment']):
            yield rows[int(key)], vote


def verify(model, draft, row, vote):
    data = dict(question=draft['question'], comment=row['text'], quote=vote['quote'],
                observation=vote['observation'])
    schema = b.object_schema(supported=dict(type='boolean'), limitation=b.STRING)
    decision = checks.call(model, 'entail', CONTEXT, data, schema, 200)
    if not decision['supported']:
        return None
    match = {k:row[k] for k in ('market','basis','url','position','intent')}
    match.update(observation=vote['observation'], limitation=decision['limitation'],
                 start=row['text'].index(vote['quote'].strip()), length=len(vote['quote'].strip()),
                 status='context')
    if vote['direction'] != 'context':
        item = dict(vote, key='one')
        refine.confirm(model, {'passages':{'one':row}}, dict(draft=draft, matches=[item]))
        match['check'] = item['check']
        if item['check']['decision'] == 'direct':
            match.update(status='direct', prediction=vote['prediction'], direction=vote['direction'])
    return match


def classify(plan, matches):
    if not plan['retained'] or plan['scope'] != 'matched':
        return 'research only'
    direct = [x for x in matches if x['status'] == 'direct']
    if not direct:
        return 'unconfirmed hypothesis'
    # Opposing outcomes in different markets merit review, never automatic publication.
    markets = defaultdict(set)
    for x in direct:
        if x['direction'] != 'supports':
            return 'challenge or conflict'
        markets[x['market']].add(x['prediction'])
    if any(len(v) > 1 for v in markets.values()):
        return 'challenge or conflict'
    if (set(markets) == set(plan['markets']) and len({x['url'] for x in direct}) >= 2
            and len({x['prediction'] for x in direct}) == 2):
        return 'contrast for review'
    return 'direct evidence only'


def audit(model, plan, rows):
    stats = Counter()
    matches = []
    draft = plan['draft']
    for batch in chunks(rows):
        for row, vote in screen(model, draft, batch):
            stats['anchored'] += 1
            stats['proposedDirect'] += int(vote['direction'] != 'context')
            result = verify(model, draft, row, vote)
            if result:
                matches.append(result)
                stats[result['status']] += 1
    return dict(stats=stats, matches=matches, result=classify(plan, matches))
