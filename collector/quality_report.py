"""Reproduce public counts from the frozen trial without exporting private excerpts."""
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import hashlib
import json

from .insight_quality import LOCK, ROOT, TOPICS, b, check_lock, exp


def summarize(topic,sample):
    result = b.read(ROOT/topic/'results.json')
    if result['protocol']!=hashlib.sha256(LOCK.read_bytes()).hexdigest() or result['variant']!='challenge':
        raise ValueError('Mismatched trial')
    # Recount the eligible initial proposals from already-paid calls.
    model = exp.Model(None,ROOT/topic/'calls')
    with redirect_stdout(StringIO()):
        edited = b.run(model,sample,[topic],'edit')
    counts,markets = Counter(),{}
    for key,cell in result['cells'].items():
        source = edited['cells'][key]
        if source['fingerprint']!=cell['fingerprint']:
            raise ValueError('Sample mismatch')
        expected = {str(i):p for i,p in enumerate(source['patterns']) if p['status']!='insufficient'}
        if expected!={k:e['seed'] for k,e in cell['entries'].items()}:
            raise ValueError('Missing lead')
        entries = []
        counts.update(threads=cell['threads'],replies=cell['replies'],proposals=source['proposed'],
                      candidates=len(expected))
        for e in cell['entries'].values():
            lead = e['accepted']
            quality = e['quality']
            if bool(lead)!=bool(quality):
                raise ValueError('Missing or unexpected editorial result')
            counts.update(retried=int('retry' in e),verified=int(bool(lead)))
            if quality:
                counts[quality['tier']]+=1
            entries.append(dict(kind=e['kind'],candidate=e['claim'],firstPass=e['stop'],
                                alternative=e['plan']['claim'] if e.get('plan') else None,
                                retry=e.get('retry',{}).get('stop'),quality=quality,
                                evidence=[dict(url=o['url'],channel=o['channel'],arm=o['arm'])
                                          for o in lead['evidence']] if lead else []))
        markets[key] = dict(threads=cell['threads'],replies=cell['replies'],proposals=source['proposed'],
                            fingerprint=cell['fingerprint'],entries=entries)
    if set(markets)!=set(edited['cells']):
        raise ValueError('Missing market')
    return dict(counts=dict(counts),markets=markets,usage=result['fullUsage'],
                editorialCalls=result['fullUsage']['requests']-result['usage']['requests'])


def report():
    check_lock()
    sample = b.read(b.SAMPLE/'sample.json')
    topics = {t:summarize(t,sample) for t in TOPICS}
    totals = Counter({k:0 for k in ['shortlist','background','disputed','verified','retried']})
    for v in topics.values():
        totals.update(v['counts'])
    usage = {k:round(sum(v['usage'][k] for v in topics.values()),9)
             for k in ('requests','apiSeconds','estimatedUSD','inputTokens','outputTokens')}
    return dict(protocol=hashlib.sha256(LOCK.read_bytes()).hexdigest(),topics=topics,
                counts=dict(totals),usage=usage)


if __name__=='__main__':
    summary = report()
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n')
    for name,entry in summary['topics'].items():
        print(name,entry['counts'])
    print(summary['counts'],summary['usage'])
