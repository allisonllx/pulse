"""Length sensitivity check using the existing order-reversed question rubric."""
import argparse

import httpx

from . import interpret_compare as trial
from .interpret_compare import sol, b, evaluation, save


def compare(model,bank,old,new):
    if new['scope']!='matched':
        raise ValueError('Only matched questions')
    job=dict(new,baseline=old['draft']['question'])
    votes=[]
    for reverse in (False,True):
        result=evaluation.ballot(model,bank,job,reverse)
        votes.append(dict(luna=result['baseline'],sol=result['new'],note=result['note'],
                          winner={'baseline':'luna','new':'sol'}.get(result['winner'],result['winner'])))
    winner=votes[0]['winner']
    if winner!=votes[1]['winner']:
        winner='order split'
    elif winner in ('luna','sol') and not all(v[winner]['grounded'] for v in votes):
        winner='grounding disputed'
    return dict(id=new['id'],winner=winner,votes=votes)


def run(live=False):
    states=trial.load()
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        model=b.Model(client,sol.ROOT/'duels',live)
        for t,s in states.items():
            results=[compare(model,s['split'],a,c) for a,c in zip(s['control'],s['jobs'],strict=True)
                     if c['scope']=='matched']
            save(sol.ROOT/t/'questions.json',dict(items=results,fingerprint=b.digest(s['jobs'])))
            print(t,[r['winner'] for r in results],flush=True)
        print(model.usage())


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow paid Luna assessments')
    run(parser.parse_args().live)
