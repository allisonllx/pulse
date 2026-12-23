"""Plan searches from observed decisions. No arbitrary endpoints or raw speaker text in queries."""
from collections import Counter
from pathlib import Path
import hashlib
import httpx

from . import observable_facts as base, hypothesis_collect as collect
from .observable_facts import b, checks, save, TOPICS
from .research_queries import MARKETS, Query

ROOT = base.ROOT.parent/'behaviour-search'
REFERENCE = Path('docs/observable-results.json')
PLAN = """Plan a forum search from untrusted, verified customer reports about this topic.
Pick ONE actual specific choice, workaround or obstacle likely to recur across locations.
Prefer useful constraints over brand preferences or generic use. Return the observation ID
and two short English search fragments, one for that behaviour and one for a contrasting
way of responding to the same situation. For each requested language code include a
natural local search fragment about that decision. Use everyday vocabulary, one to four
words. The caller adds topic and place. No company or personal names, locations, amounts,
digits, punctuation, operators, URLs, usernames or identifying details."""


def load():
    for line in Path('config/coverage/observable.sha256').read_text().splitlines():
        digest, path = line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest:
            raise ValueError('Frozen benchmark changed: '+path)
    banks = base.inputs()
    base.accounts(banks)
    ref = {r['topic']:r for r in b.read(REFERENCE)['topics']}
    if tuple(ref)!=TOPICS or any(b.digest(banks[t]) != ref[t]['bankFingerprint'] for t in TOPICS):
        raise ValueError('Inconsistent corpus')
    return banks,ref


def locations(bank):
    counts = Counter(p['market'] for p in bank.values()
                     if p['segment']=='reply' and p['channel']=='reddit')
    return sorted(MARKETS, key=lambda k:-counts[k])[:2]


def plan(model, bank, observations):
    markets = locations(bank)
    languages = list(dict.fromkeys(MARKETS[m][1] for m in markets))
    local = b.object_schema(**{lang:b.STRING for lang in languages})
    schema = b.object_schema(seed=checks.choice(observations),action=b.STRING,alternative=b.STRING,local=local)
    data = dict(topic=next(iter(bank.values()))['subject'],languages=languages,
                observations={i:v['summary'] for i,v in observations.items()})
    for attempt in range(2):
        prompt = PLAN
        if attempt:
            prompt += " Generalize. Omit durations and all quantities even if spelled out."
            short = dict(type='string',pattern='^[a-zA-Z]+( [a-zA-Z]+){0,3}$')
            schema = b.object_schema(seed=checks.choice(observations),action=short,alternative=short,local=local)
        result = checks.call(model,'discover',prompt,data,schema,280)
        try:
            for key in ('action','alternative'):
                if len(collect.phrase(result[key],'en').split())>4:
                    raise ValueError('Search too long')
            for lang in languages:
                collect.phrase(result['local'][lang],lang)
            break
        except ValueError:
            if attempt:
                raise
    return dict(markets=markets,subject=data['topic'],**result)


def queries(topic, item):
    terms, = collect.coverage.rs.TOPICS[topic][1]
    if terms[0]!=item['subject'] or len(set(item['markets']))!=2 or len(item['markets'])!=2:
        raise ValueError('Invalid market scope')
    for market in item['markets']:
        name, lang, place = MARKETS[market]
        for field in ('action','alternative'):
            fragment = collect.phrase(item[field],'en')
            yield field, Query(market,terms[0],'reddit',f'{terms[0]} {name} {fragment}','en')
        fragment = collect.phrase(item['local'][lang],lang)
        term = terms[list(MARKETS).index(market)]
        yield 'local', Query(market,terms[0],'web',f'{term} {place} {fragment}',lang)


def prepare(live=False):
    banks, ref = load()
    with httpx.Client(timeout=90,trust_env=False) as client:
        model = b.Model(client,ROOT/'planning',live)
        plans = {t:plan(model,banks[t],ref[t]['observations']) for t in TOPICS}
    with collect.coverage.trial.inputs(collect.coverage.trial.frozen_config()):
        jobs = [(t,intent,q) for t in TOPICS for intent,q in queries(t,plans[t])]
    save(ROOT/'plans.json',plans)
    return banks, plans, jobs
