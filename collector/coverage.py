"""Milestone 1. Audit, expand, classify and report, without modifying public research data."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import random

from . import coverage_collect as collect, coverage_quality as quality, coverage_luna
from .monid import save
from .coverage_quality import ROOT, TYPES
from .semantic import digest


def read(path):
    return json.loads(path.read_text())


def config():
    for line in collect.CONFIG.with_name('protocol.sha256').read_text().splitlines():
        expected, name = line.split()
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=expected:
            raise ValueError(f'Expansion protocol changed: {name}')
    return read(collect.CONFIG)


def label_path(arm,local=True):
    return ROOT/(arm+('-labels.json' if local else '-luna.json'))


def labeled(sample,local=True):
    for arm in ('baseline','extra','social'):
        rows = sample[arm]
        data = read(label_path(arm,local))
        if (data['fingerprint']!=digest(rows) or data['rubric']!=digest(quality.RUBRIC)
                or data['model']!=(quality.sem.MODEL if local else coverage_luna.luna.Luna.model)):
            raise ValueError('Labels do not match the evidence, rubric or model')
        for key,row in rows.items():
            codes = data['labels'][key]
            if len(codes)!=len(row['comments'])+1 or any(c not in quality.CODES for c in codes):
                raise ValueError('Incomplete evidence labels')
            yield dict(row,key=key,topic=key.split('-')[0],arm=arm,codes=codes)


def useful(code):
    return code in ('DC','DF','DW')


def profile(rows):
    rows = list(rows)
    good = [r for r in rows if any(map(useful,r['codes']))]
    return dict(links=len(rows),replies=sum(len(r['comments']) for r in rows),
                consumerThreads=sum(any(c.startswith('D') for c in r['codes']) for r in rows),
                useful=len(good),usefulParents=sum(useful(r['codes'][0]) for r in good),
                usefulReplies=sum(sum(map(useful,r['codes'][1:])) for r in good),
                replyOnly=sum(not useful(r['codes'][0]) for r in good),
                channels=dict(Counter(r['source'] for r in good)),
                sourceTypes=dict(Counter(TYPES[r['codes'][0][0]] for r in rows)),
                evidenceTypes=dict(Counter(c for r in good for c in sorted(set(r['codes'])) if useful(c))))


def passes(cell,minimum):
    return cell['useful']>=minimum['usefulThreads'] and len(cell['channels'])>=minimum['channels']


def comparison(rows):
    rows = list(rows)
    return dict(baseline=profile(r for r in rows if r['arm']=='baseline'),
                extra=profile(r for r in rows if r['arm']=='extra'),
                social=profile(r for r in rows if r['arm']=='social'),
                afterWeb=profile(r for r in rows if r['arm']!='social'),combined=profile(rows))


def check_sample(rows, review):
    """Check each arm against the saved, shuffled excerpt review, independent of search order."""
    rng = random.Random(review['seed'])
    counts = {}
    for arm in ('baseline','extra','social'):
        population = {r['key']:r for r in rows if r['arm']==arm}
        sample = rng.sample(sorted(population),min(review['sampleSize'],len(population)))
        decisions = {i['key']:i['review'] for i in review['items'] if i['arm']==arm}
        if set(decisions)!=set(sample):
            raise ValueError('Review is for a different sample')
        tally = Counter()
        for key in sample:
            actual = useful(decisions[key])
            predicted = any(map(useful,population[key]['codes']))
            tally['reviewUseful'] += int(actual)
            tally['modelUseful'] += int(predicted)
            tally['bothUseful'] += int(actual and predicted)
            tally['modelOnly'] += int(predicted and not actual)
            tally['reviewOnly'] += int(actual and not predicted)
        counts[arm] = dict(n=len(sample),**tally)
    return counts


def report(sample,settings,local=True):
    rows = list(labeled(sample,local))
    cells = {}
    for t in settings['topics']:
        for m in collect.MARKETS:
            cell = comparison(r for r in rows if r['topic']==t and r['market']==m)
            for key in ('baseline','afterWeb','combined'):
                cell[key]['coverageMet'] = passes(cell[key],settings['minimum'])
            cells[t+'-'+m] = cell
    return dict(batch=settings['batch'], model=quality.sem.MODEL if local else coverage_luna.luna.Luna.model,
                minimum=settings['minimum'],usage=None if local else read(ROOT/'luna'/'usage.json'),
                review=check_sample(rows,read(collect.CONFIG.with_name('review.json'))),
                fingerprints={a:digest(sample[a]) for a in ('baseline','extra','social')},
                collection=sample['stats'],baselineRemoved=sample['baselineRemoved'],
                expandedRemoved=sample['expandedRemoved'],total=comparison(rows),
                socialStats=sample['socialStats'],socialRemoved=sample['socialRemoved'],
                topics={t:comparison(r for r in rows if r['topic']==t) for t in settings['topics']},
                markets={m:comparison(r for r in rows if r['market']==m) for m in collect.MARKETS},
                intents={i:dict(inclusive=profile(r for r in rows if r['arm']=='extra' and i in r['intents']),
                                exclusive=profile(r for r in rows if r['arm']=='extra' and [i]==r['intents']))
                         for i in settings['intents']}, cells=cells)


def export_cells(result, path):
    """Aggregate counts only. Keep source texts and comment metadata in the private cache."""
    with path.open('w',encoding='utf-8',newline='') as f:
        table = csv.writer(f,lineterminator='\n')
        table.writerow(['topic','market','original_threads','original_useful','web_new_threads',
                        'web_new_useful','social_new_threads','social_new_useful','new_replies',
                        'total_threads','total_useful','total_useful_replies','useful_channels',
                        'coverage_before','coverage_after_web','coverage_after_both'])
        for name,cell in result['cells'].items():
            old,web,social,total = (cell[arm] for arm in ('baseline','extra','social','combined'))
            table.writerow([*name.rsplit('-',1),old['links'],old['useful'],web['links'],web['useful'],
                            social['links'],social['useful'],web['replies']+social['replies'],
                            total['links'],total['useful'],total['usefulReplies'],
                            ' | '.join(sorted(total['channels'])),
                            *('met' if cell[k]['coverageMet'] else 'thin'
                              for k in ('baseline','afterWeb','combined'))])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['audit','collect','social','classify','report'])
    parser.add_argument('--luna',action='store_true',help='Use the alternative Luna labels')
    parser.add_argument('--live',action='store_true',help='Allow free Monid collection or billable --luna classification')
    args = parser.parse_args()
    settings = config()
    if args.action in ('audit','collect','social'):
        with collect.trial.inputs(collect.trial.frozen_config()):
            if args.action=='audit':
                raw = collect.baseline(settings)
                base,_,dropped,_ = collect.split_sample(raw,{})
                print('Original',sum(len(rs) for rs in raw.values()),'retained',len(base),
                      'replies',sum(len(r['comments']) for r in base.values()),'removed',dict(dropped))
                return
            collect.collect(settings,args.live,args.action=='social')
        return
    sample = read(ROOT/'sample.json')
    if args.action=='classify':
        if args.luna:
            return coverage_luna.score(sample,args.live)
        for arm in ('baseline','extra','social'):
            quality.classify(sample[arm],label_path(arm))
    else:
        result = report(sample,settings,not args.luna)
        save(ROOT/'results.json',result)
        export_cells(result,ROOT/'markets.csv')
        save(ROOT/'threads.json',list(labeled(sample,not args.luna)))
        print(json.dumps(result['total'],indent=2))


if __name__=='__main__':
    main()
