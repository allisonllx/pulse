"""Apply the fixed review only to the corresponding saved Luna run."""
import csv
import json
from pathlib import Path

from .coverage import ROOT, config, labeled, passes, profile, read, report, useful
from .monid import save
from .semantic import digest


def review(rows, sample, screening):
    if digest([{k:r[k] for k in ('key','arm','codes')} for r in rows]) != screening['predictions']:
        raise ValueError('Predictions differ from the reviewed run')
    rejected = screening['rejectedModelCandidates']
    blind = {item['key']:item['review'] for item in sample['items']}
    misses = {k for k,v in blind.items() if useful(v)} | set(screening['additionalMisses'])
    flagged = {r['key'] for r in rows if any(map(useful,r['codes']))}
    if not set(rejected)<=flagged or not misses<={r['key'] for r in rows}:
        raise ValueError('Review and predictions do not match')
    kept = flagged-set(rejected)
    if any((k in kept)!=useful(blind[k]) for k in flagged.intersection(blind)):
        raise ValueError('Inconsistent sample judgments')
    for r in rows:
        key = r['key']
        if key in kept:
            r['review'] = 'confirmed'
        elif key in misses:
            r['review'] = 'missed'
        elif key in flagged or key in blind or r['arm']!='baseline':
            r['review'] = 'excluded'
        else:
            r['review'] = 'unreviewed'
    return rows


def aggregate(rows, settings):
    result = {}
    for arm in ('baseline','extra','social','afterWeb','combined'):
        group = [r for r in rows if r['arm']==arm or arm=='combined'
                 or (arm=='afterWeb' and r['arm']!='social')]
        confirmed = [r for r in group if r['review']=='confirmed']
        result[arm] = dict(confirmed=len(confirmed),
                           coverageMet=passes(profile(confirmed),settings['minimum']),
                           missed=sum(r['review']=='missed' for r in group),
                           unreviewed=sum(r['review']=='unreviewed' for r in group))
    return result


def main():
    settings = config()
    sample = read(ROOT/'sample.json')
    result = report(sample,settings,local=False)
    screening = read(Path('config/coverage/screen.json'))
    if result['fingerprints'] != screening['fingerprints']:
        raise ValueError('Evidence differs from the reviewed run')
    rows = review(list(labeled(sample,local=False)),read(Path(screening['sample'])),screening)
    result['totalReview'] = aggregate(rows,settings)
    for intent,metrics in result['intents'].items():
        group = [r for r in rows if r['arm']=='extra' and intent in r['intents']]
        metrics['reviewedUseful'] = sum(r['review'] in ('confirmed','missed') for r in group)
    for category in ('topics','markets','cells'):
        for key,value in result[category].items():
            group = [r for r in rows if key in (r['topic'],r['market'],r['topic']+'-'+r['market'])]
            value['screen'] = aggregate(group,settings)
    with (ROOT/'screened-markets.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['topic','market','base_links','web_added_links','social_added_links',
                         'base_replies','added_replies','baseline_screened_useful','web_screened_useful',
                         'social_screened_useful','combined_screened_useful','new_useful_missed_by_model',
                         'all_new_useful_reviewed','coverage_before','coverage_after_web','coverage_after'])
        for key,entry in result['cells'].items():
            s = entry['screen']
            missed = s['extra']['missed']+s['social']['missed']
            writer.writerow([*key.rsplit('-',1),*[entry[a]['links'] for a in ('baseline','extra','social')],
                             entry['baseline']['replies'],entry['extra']['replies']+entry['social']['replies'],
                             *[s[a]['confirmed'] for a in ('baseline','extra','social','combined')],
                             missed,missed+s['extra']['confirmed']+s['social']['confirmed'],
                             *['met' if s[a]['coverageMet'] else 'thin' for a in ('baseline','afterWeb','combined')]])
    with (ROOT/'new-evidence.csv').open('w',encoding='utf-8',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['topic','market','location_basis','search','intents','source','review','url'])
        for r in rows:
            if r['arm']!='baseline' and r['review'] in ('confirmed','missed'):
                writer.writerow([r['topic'],r['market'],r['basis'],r['arm'],' | '.join(r['intents']),
                                 r['source'],r['review'],r['url']])
    save(ROOT/'reviewed-threads.json',rows)
    (ROOT/'reviewed.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')


if __name__=='__main__':
    main()
