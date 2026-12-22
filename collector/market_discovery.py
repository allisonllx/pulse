"""Rebuild the six-topic market comparison from the expanded sample, cache-only by default."""
import argparse

import httpx

from . import hypothesis_discovery as h
from . import market_alternatives, market_choices, market_counters, market_extended
from . import market_pairs, market_review, market_routes, market_search, market_seeds
from .market_seeds import ROOT, TOPICS, b, save
from .market_report import report


def discover(client, topic, live):
    folder = ROOT/topic
    bank = b.read(folder/'search.json')
    model = b.Model(client,folder/'calls',live)
    first = market_pairs.run(model,bank)
    save(folder/'pairs.json',first)
    wider = market_alternatives.run(model,bank,first)
    save(folder/'alternatives.json',wider)
    seen = {frozenset((p['a'],p['b'])) for stage in (first,wider)
            for p in stage['pairs'] if p['reason']=='accepted'}
    model = b.Model(client,folder/'calls',live,reuse=h.ROOT/topic/'calls')
    checked = market_extended.extend(model,topic,bank)
    extended = dict(fingerprint=b.digest(bank),checked=checked,usage=model.usage())
    save(folder/'extended.json',extended)
    model = b.Model(client,folder/'calls',live)
    save(folder/'choices.json',market_choices.run(model,bank,extended,seen))


def review(client, live, initial):
    market_counters.run(initial=initial)
    suffix = '-first.json' if initial else '.json'
    for topic in TOPICS:
        folder = ROOT/topic
        bank = b.read(folder/'search.json')
        model = b.Model(client,folder/'calls',live)
        result = market_review.run(model,bank,b.read(folder/('counters'+suffix)))
        save(folder/('review'+suffix),result)
        if initial:
            model = b.Model(client,folder/'calls',live)
            routes = market_routes.run(model,folder)
            save(folder/'routes.json',dict(fingerprint=b.digest(bank),pairs=routes,usage=model.usage()))


def run(live=False):
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        for topic in TOPICS:
            folder = ROOT/topic
            model = b.Model(client,folder/'calls',live)
            save(folder/'seeds.json',market_seeds.run(model,topic))
        market_search.run()
        for topic in TOPICS:
            discover(client,topic,live)
        review(client,live,initial=True)
        # Content-addressed calls reuse the first decisions, including rejections.
        review(client,live,initial=False)
    return report()


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow billable Luna cache misses')
    print(run(parser.parse_args().live)['totals'])
