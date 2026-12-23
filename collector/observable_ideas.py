"""Compare retained historical ideas with new explanations under a common blind rubric."""
import httpx

from .observable_facts import ROOT, TOPICS, b, checks, previous
from . import market_interpret as first, interpret_sol as sol
from .interpret_compare import evidence_card

GRADE = """Evaluate a research idea against exactly the two untrusted sources.
Is it grounded in both speakers' actual roles and details without assuming unobserved
actions or claiming prevalence, national differences, medical causes or motives?
Does the proposed test distinguish plausible competing explanations of one real choice?
Novelty: 0 restatement, 1 useful new angle, 2 surprising reversal or connection.
Depth: 0 generic, 1 tangible constraint, 2 distinct competing mechanisms.
Value: 0 no clear decision, 1 practical research question, 2 concrete design decision.
Reject manufactured conditions or false dichotomies. Proposing a clearly conditional
experiment is fine. State the most important limitation briefly. No names or quotes."""


def grade(model, passages, draft):
    flag = dict(type='boolean')
    score = dict(type='integer',enum=[0,1,2])
    schema = b.object_schema(grounded=flag,discriminating=flag,novelty=score,depth=score,value=score,
                             reason=b.STRING)
    votes = []
    for order in (passages, passages[::-1]):
        data = dict(sources=order, proposal=evidence_card(draft))
        votes.append(checks.call(model,'editorial',GRADE,data,schema,230))
    return assess(votes)


def assess(votes):
    if len(votes) != 2:
        raise ValueError('Two orders required')
    scores = {k:min(v[k] for v in votes) for k in ('novelty','depth','value')}
    passes = all(v['grounded'] and v['discriminating'] for v in votes)
    tier = 'withheld'
    if passes and min(scores.values()) >= 1:
        tier = 'standout' if min(scores.values()) == 2 else 'useful'
    return dict(tier=tier, scores=scores, votes=votes)


def control(client):
    states = previous.load()
    previous.escalate(client,states,False)
    for t,state in states.items():
        for job in state['hybrid']:
            if job['action'] in previous.KEPT:
                passages = [state['split']['passages'][k]['text'] for k in job['refs']]
                yield t,job,passages


def prepare(bank, facts, lead):
    refs = [facts[i]['key'] for i in lead['ids']]
    observations = {side:dict(answer=facts[i]['fact'],voice='experience')
                    for side,i in zip(first.SIDES,lead['ids'],strict=True)}
    return dict(passages=bank),dict(refs=refs,observations=observations),[bank[k]['text'] for k in refs]


def shortlist(results, patterns):
    def priority(t):
        lead = patterns[t]['lead']
        return (lead['patternLinks'], lead['scope']=='market-linked', not lead['sharedThread'],
                sum(results[t]['luna']['scores'].values()))
    return sorted((t for t,x in results.items() if 'luna' in x and x['luna']['tier']=='withheld'),
                  key=priority, reverse=True)[:3]


def run(banks, observations, patterns, live=False, allow_sol=False):
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        judge = b.Model(client,ROOT/'judges',live)
        luna = b.Model(client,ROOT/'drafts',live)
        generator = sol.Generator(client,allow_sol)
        generator.folder = ROOT/'generation'
        generator.spent = sum(sol.price(b.read(p)['usage']) for p in generator.folder.glob('*.json'))
        results = {t:dict(previous=[]) for t in TOPICS}
        for t,job,passages in control(client):
            results[t]['previous'].append(dict(id=job['id'],question=job['draft']['question'],
                **grade(judge,passages,job['draft'])))
        def propose(t,model,name):
            bank,job,passages = prepare(banks[t],observations[t]['facts'],patterns[t]['lead'])
            draft = first.generate(model,bank,job)
            rating = grade(judge,passages,draft)
            results[t][name] = rating
            if rating['tier'] != 'withheld':
                results[t]['interpretation'] = dict(model=name,tier=rating['tier'],**evidence_card(draft))
            print(t,name,rating['tier'],flush=True)
        for t in TOPICS:
            if patterns[t]['lead']:
                propose(t,luna,'luna')
        for t in shortlist(results,patterns):
            propose(t,generator,'sol')
        return results
