"""Export public, ranked leads, keeping all raw excerpts and unconfirmed hypotheses private."""
from collections import Counter
import hashlib
import json

from . import hypothesis_discovery as h
from .luna_benchmark import price

LABELS = ('standout','useful','ordinary')


def card(key,kind,claim,refs,interest,counters=0,strict=None):
    return dict(cell=key,kind=kind,claim=claim,interest=interest,
                evidence='one account' if len(refs)==1 else 'two threads',
                channels=len({e['channel'] for e in refs}),opposingReports=counters,
                sources=[dict(url=e['url'],channel=e['channel'],arm=e['arm']) for e in refs],
                earlierTier=strict['tier'] if strict else None)


def order(item):
    score = item['interest']
    return (LABELS.index(score['tier']),-score['total'],-len(item['sources']),item['cell'])


def select(items):
    """Use one result per supporting source set and speaker role."""
    visible = [p for p in items if p['interest']['tier'] in LABELS]
    seen = set()
    ranked = []
    for item in sorted(visible,key=order):
        key = (item['cell'],item['kind'],tuple(sorted(h.b.url_key(s['url']) for s in item['sources'])))
        if key not in seen:
            ranked.append(item)
            seen.add(key)
    return ranked


def summarize():
    h.check_lock()
    events,baseline,stats,usage = [],[],{},{}
    control,recovered = [],[]
    attempts = Counter()
    lock = hashlib.sha256(h.LOCK.read_bytes()).hexdigest()
    for topic in h.TOPICS:
        run = h.b.read(h.ROOT/topic/'results.json')
        prior = h.b.read(h.quality.ROOT/topic/'results.json')
        previous = h.b.read(h.ROOT/topic/'control.json')
        diagnostic = h.b.read(h.ROOT/topic/'recovery.json')
        if diagnostic['original']!=h.b.digest(run['cells']):
            raise ValueError('Recovery used different hypotheses')
        if run['lock']!=lock or run['topic']!=topic or run['cells'].keys()!=prior['cells'].keys():
            raise ValueError('Experiment mismatch')
        calls = [h.b.read(p) for p in (h.ROOT/topic/'calls').glob('*.json')]
        # The shared cache also includes follow-up experiments after the first run.
        # Compare only the calls actually consumed by each pipeline.
        def cost(metrics):
            return {k:v for k,v in metrics.items() if k!='cumulativeEstimatedUSD'}
        usage[topic] = dict(current=cost(run['discovery']),prior=cost(prior['fullUsage']),
                            newRequests=len(calls),newUSD=sum(price(c['usage']) for c in calls)/1e8)
        for key,cell in run['cells'].items():
            old = prior['cells'][key]
            if old['fingerprint']!=cell['fingerprint']:
                raise ValueError('Different inputs')
            for branch,dest in [(previous,control),(diagnostic,recovered)]:
                extra = branch['cells'][key]
                if extra['fingerprint']!=cell['fingerprint']:
                    raise ValueError('Diagnostic sample mismatch')
                for s in extra['seeds']:
                    if s['validation']['direct']:
                        dest.append(card(key,s['kind'],s['fact'],[s['validation']],s['interest']))
                    for test in s.get('tests',[]):
                        attempts['recoveryTests']+=1
                        attempts['recoveryPairs']+=int(bool(test['accepted']))
            counts = Counter(threads=old['threads'],replies=old['replies'],seeds=len(cell['seeds']),
                             supported=0,tests=0,pairs=0,review=0,prior=len(cell['baseline']))
            for p in cell['baseline']:
                baseline.append(card(key,p['kind'],p['claim'],p['evidence'],p['interest'],strict=p['strict']))
            for seed in cell['seeds']:
                if seed['validation']['direct']:
                    counts['supported']+=1
                    events.append(card(key,seed['kind'],seed['fact'],[seed['validation']],seed['interest']))
                    counts['review']+=int(seed['interest']['tier']=='review')
                for test in seed['tests']:
                    counts['tests']+=1
                    attempts['seedSupported']+=int(test['observations'][0]['direct'])
                    attempts['additionalDirect']+=sum(x['direct'] for x in test['observations'][1:])
                    attempts['counterexamples']+=test['counterexamples']
                    if not test['accepted']:
                        continue
                    counts['pairs']+=1
                    counts['review']+=int(test['interest']['tier']=='review')
                    events.append(card(key,test['kind'],test['claim'],test['accepted']['evidence'],
                                       test['interest'],test['counterexamples'],test['strict']))
            stats[key] = dict(counts)
    ranked = select(events)
    totals = {k:dict(Counter(x['interest']['tier'] for x in ranked if x['evidence']==k))
              for k in ('one account','two threads')}
    for group,origin in ((events,'discovery'),(control,'previous'),(recovered,'narrowed')):
        for p in group:
            p['origin'] = origin
    return dict(protocol=lock,markets=stats,counts=totals,ranked=ranked,
                previousSingles=select(control),narrowed=select(recovered),
                combined=select(events+control+recovered),checks=dict(attempts),
                baselineUnderNewRanking=select(baseline),baselineEvaluated=len(baseline),
                baselineStrict=sum(p['earlierTier']=='shortlist' for p in baseline),
                newStrict=sum(p['earlierTier']=='shortlist' for p in events),usage=usage)


if __name__=='__main__':
    data = summarize()
    (h.ROOT/'comparison.json').write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    print(data['counts'])
    for item in data['ranked']:
        print(item['cell'],item['interest']['tier'],item['evidence'],item['claim'])
