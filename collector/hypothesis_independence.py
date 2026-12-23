"""Resolve account overlap privately for direct hits. Unknown is never independent."""
from .hypothesis_collect import evidence, b
from .hypothesis_verify import classify


def account(value):
    if not isinstance(value, str):
        return None
    name = value.casefold().strip().removeprefix('u/')
    return None if name in ('', 'deleted', '[deleted]', '[removed]', 'automoderator', 'unknown') else name


def identify(comments, text):
    key = b.normalize(text)
    if len(key) < 24:
        return None
    authors = [account(r.get('author')) for r in comments
               if key in b.normalize(b.redact(evidence.clean(r.get('text'))))]
    return authors[0] if len(authors) == 1 else None


def check(api, match, rows, originals):
    # Only compare Reddit accounts within the original market. Confirm the exact
    # original unit, since a search snippet can be a different person from the OP.
    if match['basis'] != 'local community':
        return 'location uncertain', None
    refs = [p for p in originals if p['market'] == match['market']]
    if len(refs) != 1 or refs[0]['channel'] != 'reddit':
        return 'unknown account', None
    old = refs[0]
    current, = [r for r in rows if r['url'] == match['url'] and r['position'] == match['position']]
    if current['site'] != 'reddit':
        return 'unknown account', None
    def lookup(url, text):
        parsed = evidence.source_url(url)
        if not parsed or parsed[0] != 'reddit' or parsed[1] != url:
            return None
        result = api.fetch('/free/reddit/comments', dict(post=url, limit=20))
        if result['status'] not in ('ok', 'empty'):
            if result['status'] == 'uncached':
                raise RuntimeError('Missing identity check in private cache')
            return None
        return identify(result['rows'], text)
    new_name = lookup(current['url'], current['text'])
    old_name = lookup(old['url'], old['text']) if new_name else None
    if not old_name or not new_name:
        return 'unknown account', None
    if old_name == new_name:
        return 'same account', None
    return 'distinct local account', new_name


def apply(api, state, plan, rows, result, accounts):
    job = next(j for j in state['hybrid'] if j['id'] == plan['id'])
    originals = [state['split']['passages'][k] for k in job['refs']]
    for match in result['matches']:
        if match['status'] != 'direct':
            continue
        reason, author = check(api, match, rows, originals)
        if author and author in accounts:
            reason = 'repeat account'
        match['independence'] = reason
        if reason != 'distinct local account':
            result['stats']['direct'] -= 1
            result['stats']['excluded'] += 1
            match['status'] = 'excluded'
        else:
            accounts.add(author)
    result['result'] = classify(plan, result['matches'])
