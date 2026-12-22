"""Offline, label-blind evaluation of the local verifier on independent examples."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
import json
from pathlib import Path
from time import perf_counter

from . import reasoning as rf
from . import verifier

FIXTURES = Path('config/verifier/benchmark.json')


def score(rows):
    tp = sum(r['expected'] and r['predicted'] for r in rows)
    tn = sum(not r['expected'] and not r['predicted'] for r in rows)
    fp = sum(not r['expected'] and r['predicted'] for r in rows)
    fn = sum(r['expected'] and not r['predicted'] for r in rows)
    return dict(n=len(rows), correct=tp+tn, tp=tp, tn=tn, fp=fp, fn=fn)


def benchmark(split, infer, output, workers=1, *, model=rf.MODEL):
    tests = json.loads(FIXTURES.read_text())
    run = dict(model=model, fixtures=rf.sem.digest(tests),
               instructions=rf.sem.digest(verifier.INSTRUCTIONS), split=split, stages={})
    def classify_one(item):
        stage,case = item
        start = perf_counter()
        predicted = verifier.classify(stage,case,infer)
        return stage,dict(id=case['id'],expected=case['expected'],predicted=predicted,
                          seconds=round(perf_counter()-start,3))

    items = [(stage,c) for stage,cases in tests.items() for c in cases if c['set']==split]
    started = perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for stage,row in executor.map(classify_one,items):
            record = run['stages'].setdefault(stage,dict(cases=[]))
            record['cases'].append(row)
            record['score'] = score(record['cases'])
            run['elapsed'] = round(perf_counter()-started,3)
            print(stage,row['id'],record['score'],flush=True)
            rf.save(output,run)
    return run


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('split',choices=['development','holdout'])
    parser.add_argument('--model',choices=rf.LOCAL_MODELS,default=rf.MODEL)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--workers',type=int,choices=range(1,9),default=1,
                        help='Independent local requests in flight. No prompts are combined.')
    args=parser.parse_args()
    folder=rf.ROOT/'benchmark'
    if args.model!=rf.MODEL:
        folder=folder/args.model.replace(':','-')
    benchmark(args.split,partial(rf.infer,model=args.model),args.output or folder/(args.split+'.json'),
              args.workers,model=args.model)
