"""Retain prior interpretations. Spend Sol calls only on new, unresolved leads."""
import httpx

from . import observable_ideas as ideas, observable_patterns as patterns, interpret_sol as sol
from .behaviour_search import ROOT, TOPICS, base, b, REFERENCE
from .market_interpret import generate
from .interpret_compare import evidence_card


def involves_new(lead):
    return bool(lead and any(i.startswith('n') for i in lead['ids']))


def run(expanded, live=False, allow_sol=False):
    control = {x['topic']:x for x in b.read(REFERENCE)['topics']}
    results = {t:dict(previous=control[t].get('interpretation')) for t in TOPICS}
    groups = {t:dict(expanded[t][2]) for t in TOPICS}
    with httpx.Client(timeout=90,trust_env=False) as client:
        judge = b.Model(client,ROOT/'judges',live,reuse=base.ROOT/'judges')
        luna = b.Model(client,ROOT/'drafts',live,reuse=base.ROOT/'drafts')
        generator = sol.Generator(client,allow_sol)
        generator.folder = ROOT/'generation'
        generator.spent = sum(sol.price(b.read(p)['usage']) for p in generator.folder.glob('*.json'))
        def propose(topic,model,name):
            sources,facts,analysis = expanded[topic]
            bank,job,passages = ideas.prepare(sources,facts,analysis['lead'])
            draft = generate(model,bank,job)
            rating = ideas.grade(judge,passages,draft)
            results[topic][name] = rating
            if rating['tier']!='withheld':
                results[topic]['added'] = dict(model=name,tier=rating['tier'],**evidence_card(draft))
        for t in TOPICS:
            # A previously retained pair may still win the only slot in the combined
            # pool. Give the new evidence one separate chance, under identical gates.
            if not involves_new(groups[t]['lead']):
                bank,facts,_ = expanded[t]
                fresh = {i:x for i,x in facts.items() if i.startswith('n')}
                sources = {i:bank[x['key']] for i,x in fresh.items()}
                if len(fresh)>=2:
                    lead = patterns.find_lead(judge,fresh,sources,groups[t]['groups'])
                    if not lead:
                        lead = patterns.find_lead(judge,fresh,sources,groups[t]['groups'],local=False)
                    groups[t]['lead'] = lead
            if involves_new(groups[t]['lead']):
                results[t]['lead'] = groups[t]['lead']
                propose(t,luna,'luna')
        for t in ideas.shortlist(results,groups):
            propose(t,generator,'sol')
    return results
