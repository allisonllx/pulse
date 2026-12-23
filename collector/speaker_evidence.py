"""Separate stored voices by exact cached title and reply boundaries without adding text."""
from collections import defaultdict
from html import unescape
import re

from . import coverage_collect as collection, market_native, market_react, market_counters
from .coverage_luna import redact
from .market_seeds import ROOT, TOPICS, b
from .research_evidence import clean, source_url

# A rendered comment header in a search excerpt. Never interpret usernames as identity.
HEADER = re.compile(r'##\s+\[redacted\]\s*·\s*\d+\s+points?\b\s*',re.I)


def titles():
    config = b.read(collection.CONFIG)
    index = defaultdict(set)
    for folder in (collection.rs.ROOT/config['batch'],collection.CACHE):
        if not folder.is_dir():
            raise ValueError('Missing private metadata cache')
        for path in sorted(folder.glob('*.json')):
            for row in b.read(path)['rows']:
                if not row.get('title'):
                    continue
                parsed = source_url(row.get('url',''))
                if parsed:
                    title = redact(clean(unescape(row['title'])))
                    if title:
                        index[b.url_key(parsed[1])].add(title)
    return index


def separate(p,index):
    """Return exact, non-overlapping substrings. Never infer that two spans share an author."""
    text = p['text']
    parts = []
    def append(kind,start,end):
        raw = text[start:end]
        span = raw.strip()
        if span:
            offset = start + len(raw)-len(raw.lstrip())
            parts.append(dict(p,text=span,segment=kind,start=offset,end=offset+len(span)))
    if p['passage']:
        append('reply',0,len(text))
        return parts
    candidates = [s for s in index.get(b.url_key(p['url']),()) if text.startswith(s+' ')]
    pos = 0
    if len(candidates)==1:
        pos = len(candidates[0])
        append('title',0,pos)
    for header in HEADER.finditer(text,pos):
        append('excerpt' if pos else 'unresolved',pos,header.start())
        pos = header.end()
    append('excerpt' if pos else 'unresolved',pos,len(text))
    return parts


def partition(bank,index):
    out = {}
    ids = {}
    for k,p in bank['passages'].items():
        parts = separate(p,index)
        if not parts:
            raise ValueError('Empty source')
        ids[k]=[]
        for i,part in enumerate(parts):
            ref = f'{k}/{i}'
            ids[k].append(ref)
            out[ref]=part
    return dict(passages=out,ids=ids,topic=bank['topic'])


def candidates(topic,bank):
    """Freeze all eligible attempts, keeping one attempt per passage pair, passes first."""
    folder = ROOT/topic
    fingerprint = b.digest(bank)
    prior = b.read(folder/'review.json')
    added = b.read(market_native.OUTPUT/topic/'trace.json')
    if prior['fingerprint']!=fingerprint or added['fingerprint']!=fingerprint:
        raise ValueError('Stale source data')
    reviewed = {(x['a'],x['b'],x['stage']):x['reason'] for x in prior['results']}
    rows = []
    for stage in market_counters.STAGES:
        stage_data = b.read(folder/(stage+'.json'))
        if stage_data['fingerprint']!=fingerprint:
            raise ValueError('Stale candidates')
        for x in stage_data['pairs']:
            reason = x['reason']
            if reason=='accepted':
                reason = reviewed.get((x['a'],x['b'],stage),'duplicate')
            rows.append(dict(x,reason=reason))
    rows.extend(x for turn in added['history'] for x in turn['outcomes'])
    seen = set()
    ps = bank['passages']
    for x in sorted(rows,key=lambda v:v['reason']!='accepted'):
        a,c = x['a'],x['b']
        pair = frozenset((a,c))
        if pair in seen or x['reason'] in ('duplicate','outside search'):
            continue
        if ps[a]['market']==ps[c]['market'] or len(market_react.url_pair(ps,a,c))!=2:
            raise ValueError('Invalid prior comparison')
        seen.add(pair)
        yield {k:x[k] for k in ('a','b','reason','question')}


def prepare():
    index = titles()
    states = {}
    for t in TOPICS:
        raw = b.read(ROOT/t/'search.json')
        split = partition(raw,index)
        rows = list(candidates(t,raw))
        matched = sum(p['segment']=='title' for p in split['passages'].values())
        affected = [x for x in rows if any(len(split['ids'][x[k]])>1 for k in ('a','b'))]
        states[t]=dict(raw=raw,split=split,matched=matched,rows=rows,affected=affected)
    return states


if __name__=='__main__':
    for t,s in prepare().items():
        print(t,s['matched'],len(s['split']['passages']),len(s['rows']),len(s['affected']),
              sum(x['reason']=='accepted' for x in s['rows']))
