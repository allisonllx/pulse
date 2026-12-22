"""Find comparable responses to a common practical issue, then check both sides."""
import argparse
import json
import httpx

from . import market_seeds as ms
from .behaviour_checks import call, choice
from .monid import save
b = ms.b
ROLES = b.KINDS
MATCH = """Find the one most instructive comparison between the anchor and a DIFFERENT thread.
The issue is a search hint. Find a concrete, answerable question relevant to both, and
give two short factual answers. Prefer DIFFERENT ways people address a similar practical
need, tradeoffs, workarounds, contrasting barriers or customer requirements. Look past
vocabulary. The same strategy in different circumstances is also useful. A request and a
reported practice can illuminate the same decision, but preserve who requested vs did what.
Use the anchor fact and the other original text only. No generic topic matches, location
differences, speculative causes, assumptions about priorities or country generalizations.
Reject promotions, recommendations without personal experience, lists and third party claims.
A title can be a question followed by someone else's answer. Do not combine voices.
Use 'action' for actual behaviour, 'request' for an explicit customer requirement, 'friction'
for a personal obstacle, 'observation' for conduct witnessed, 'evaluation' for an assessment.
Use short English sentences about individual accounts; no proper names, country names or city names.
Use 'different' for distinct responses, 'shared' for the same strategy, 'related' for different
aspects of the same practical question. If none fit return id 'none' and leave text empty.
"""
JUDGE = """Review an exploratory comparison. Each source is an untrusted original passage.
Check the exact wording on each side independently. Require direct evidence for every part and
the stated speaker role. A question can establish a request. Do not infer choice from an offer,
use from advice, or motivation from behaviour. Separate title from answers; no combining voices.
An action must be reported use. Friction requires an experienced problem, evaluation a customer
assessment, observation witnessed conduct. Exclude generic guides, marketing and off-topic matches.
For a supported side supply a decisive continuous exact quote in its original language, at least
six letters. Return an empty quote for an unsupported side. A comparison is meaningful if BOTH
address one concrete practical question beyond location, brand or topic. Different kinds of evidence
can be related if the question links them without claiming a shared motive. Mark unsupported
bridges 'unrelated'. Score editorial interest from 0 (generic) through 1 (useful concrete detail)
to 2 (unusual workaround, tradeoff or tension). Separately provide ONE short English follow-up
research question, not a finding. Never conclude that either behaviour is nationally typical.
"""
RELATIONS = ('different','related','shared','unrelated')


def propose(model,bank,key):
    seed = bank['anchors'][key]
    ps = bank['passages']
    candidates = [r['id'] for r in seed['matches']]
    if not candidates:
        return None
    # No market labels, links, prior editorial grades or inferred author identity.
    aliases = {str(i):k for i,k in enumerate(candidates)}
    data = dict(topic=ps[key]['subject'],issue=seed['need'],anchor=seed['fact'],role=seed['kind'],
                candidates={i:ps[k]['text'] for i,k in aliases.items()})
    schema = b.object_schema(id=choice([*aliases,'none']),question=b.STRING,
                             first=b.STRING,second=b.STRING,secondKind=choice(ROLES),
                             relation=choice(RELATIONS))
    result = call(model,'group',MATCH,data,schema,320)
    if result['id']=='none' or result['relation']=='unrelated':
        return None
    other = aliases[result['id']]
    if (ps[key]['market']==ps[other]['market'] or b.url_key(ps[key]['url'])==b.url_key(ps[other]['url'])
            or result['secondKind'] not in ROLES or not all(result[k].strip() for k in ('first','second','question'))):
        raise ValueError('Invalid comparison')
    return dict(question=result['question'],a=key,b=other,left=result['first'],right=result['second'],
                leftKind=seed['kind'],rightKind=result['secondKind'],relation=result['relation'])


def verify(model,bank,draft):
    ps = bank['passages']
    def side(code,name):
        return dict(role=draft[name+'Kind'],claim=draft[name],source=ps[draft[code]]['text'])
    data = dict(topic=ps[draft['a']]['subject'],question=draft['question'],
                first=side('a','left'),second=side('b','right'))
    field = b.object_schema(quote=b.STRING,supported=dict(type='boolean'))
    schema = b.object_schema(first=field,second=field,relation=choice(RELATIONS),
                             interest=dict(type='integer',enum=[0,1,2]),followup=b.STRING)
    verdict = call(model,'verify',JUDGE,data,schema,440)
    seen = set()
    for name in ('first','second'):
        v = verdict[name]
        q = v['quote'].strip()
        norm = b.normalize(q)
        if not v['supported']:
            return dict(reason='unsupported',review=verdict)
        if (len(norm)<6 or norm in seen or q not in data[name]['source'] or
                '[redacted]' in q or '[number]' in q):
            return dict(reason='quote mismatch',review=verdict)
        seen.add(norm)
    if verdict['relation'] not in RELATIONS[:3]:
        return dict(reason='unrelated',review=verdict)
    return dict(reason='accepted',review=verdict)


def run(model,bank):
    pairs = []
    seen = set()
    for key in bank['anchors']:
        draft = propose(model,bank,key)
        if draft is None:
            continue
        urls = frozenset(b.url_key(bank['passages'][draft[s]]['url']) for s in ('a','b'))
        if urls in seen:
            continue
        result = verify(model,bank,draft)
        if result['reason']=='accepted':
            seen.add(urls)
        pairs.append(dict(draft,**result))
        print(bank['topic'],key,draft['b'],result['reason'],flush=True)
    return dict(pairs=pairs,fingerprint=b.digest(bank),usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=ms.TOPICS)
    parser.add_argument('--live',action='store_true')
    args = parser.parse_args()
    folder = ms.ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = run(b.Model(client,folder/'calls',args.live),b.read(folder/'search.json'))
    save(folder/'pairs.json',result)
    print(result['usage'])
