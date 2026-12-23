"""Matched results for the two speaker replays and the saved native tool run."""
from collections import Counter
import hashlib
from pathlib import Path

from . import market_native_eval as native, market_react_eval as rubric, market_report
from .luna_benchmark import price
from .market_speakers import OUTPUT, ARMS, b, evidence, save


def original():
    ref = b.read(native.REFERENCE)
    current = b.read(Path('docs/market-native-results.json'))
    topics = {}
    for base,new in zip(ref['topics'],current['topics'],strict=True):
        if base['topic']!=new['topic'] or base['fingerprint']!=new['fingerprint']:
            raise ValueError('Unmatched native sample')
        entries = [x for x in base['leads'] if x['round']==0]+new['leads']
        topics[base['topic']]=dict(fingerprint=base['fingerprint'],leads=entries)
    return topics


def key(lead):
    return frozenset((b.url_key(lead[s]['url']),lead[s]['passage']) for s in ('left','right'))


def unique(leads):
    # Count each distinct pair of threads once, even if different replies qualified.
    ordered = sorted(leads,key=market_report.priority,reverse=True)
    seen = set()
    for x in ordered:
        urls = native.pair(x)
        if len(urls)!=2:
            raise ValueError('Repeated source')
        if urls not in seen:
            seen.add(urls)
            yield x


def compare(s,prior,data):
    ps = s['raw']['passages']
    if (prior['fingerprint']!=data['fingerprint'] or b.digest(s['raw'])!=data['fingerprint']
            or b.digest(s['split'])!=data['partition'] or s['affected']!=data['pairs']):
        raise ValueError('Speaker evaluation inputs changed')
    ref = {key(x):x for x in prior['leads']}
    def identity(x):
        return frozenset((b.url_key(ps[x[k]]['url']),ps[x[k]]['passage']) for k in ('a','b'))
    if {identity(x) for x in s['rows'] if x['reason']=='accepted'}!=set(ref):
        raise ValueError('Unexpected native lead set')
    carry = [ref[identity(x)] for x in s['rows'] if x not in data['pairs'] and x['reason']=='accepted']
    groups = dict(current=prior['leads'])
    matrix = Counter()
    for x,a,c in zip(data['pairs'],data['results']['merged'],data['results']['separated'],strict=True):
        matrix[''.join('1' if r['reason']=='accepted' else '0' for r in (x,a,c))]+=1
    for arm in ARMS:
        accepted = []
        for row,entry in zip(data['pairs'],data['results'][arm],strict=True):
            if entry['reason']!='accepted':
                continue
            lead = entry['lead']
            if key(lead)!=identity(row):
                raise ValueError('Comparison changed sources')
            accepted.append(lead)
        groups[arm]=list(unique(carry+accepted))
    return groups,dict(matrix)


def metrics(leads):
    scores = [x['assessment']['total'] for x in leads if x['assessment']['tier']!='review']
    return dict(rubric.stats(leads),highest=max(scores,default=None),
                noveltyTwo=sum(x['assessment']['scores']['novelty']==2 for x in leads
                               if x['assessment']['tier']!='review'))


def run():
    for line in Path('config/coverage/market-speakers.sha256').read_text().splitlines():
        expected,path = line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('Changed protocol: '+path)
    prior = original()
    topics = []
    matrix = Counter()
    costs = Counter()
    all_calls = []
    title_counts = Counter()
    overall = {k:[] for k in ('current',*ARMS)}
    for t,s in evidence.prepare().items():
        data = b.read(OUTPUT/t/'results.json')
        groups,changes=compare(s,prior[t],data)
        matrix.update(changes)
        all_calls.extend(b.read(p) for p in (OUTPUT/t/'calls').glob('*.json'))
        diagnostics=[]
        for item in b.read(OUTPUT/t/'titles.json'):
            original_result=data['results']['separated'][item['index']]
            if item['before']!=original_result['reason']:
                raise ValueError('Mismatched diagnostic')
            title_counts['checked']+=1
            title_counts['before']+=int(item['before']=='accepted')
            title_counts['after']+=int(item['reason']=='accepted')
            if item['before']!=item['reason']:
                diagnostics.append(dict(before=item['before'],after=item['reason'],
                                        lead=item.get('lead'),previous=original_result.get('lead')))
        costs.update({k:data['usage'][k] for k in ('requests','apiSeconds','estimatedUSD')})
        for arm,leads in groups.items():
            overall[arm].extend(leads)
        topics.append(dict(topic=t,matchedTitles=s['matched'],units=len(s['split']['passages']),
                           candidates=len(s['rows']),retested=len(s['affected']),changes=changes,
                           groups=groups,titleChanges=diagnostics,
                           fingerprint=data['fingerprint'],partition=data['partition']))
    summary = dict(metrics={k:metrics(v) for k,v in overall.items()},
                   changes=dict(matrix),mainCosts={k:round(v,10) for k,v in costs.items()},
                   titleCheck=dict(title_counts),
                   totalCosts=dict(requests=len(all_calls),
                       estimatedUSD=sum(price(c['usage']) for c in all_calls)/1e8,
                       apiSeconds=round(sum(c['seconds'] for c in all_calls),3)))
    report = dict(scope='Exploratory comparisons of cached excerpts. Unit boundaries do not establish authorship.',
                  legend='Changes are acceptance bits in order current, merged retry, separated retry. Affected passage pairs only.',
                  summary=summary,topics=topics)
    save(OUTPUT/'summary.json',report)
    print(summary)


if __name__=='__main__':
    run()
