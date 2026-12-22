"""Discover and check repeated customer behaviour within a single market at a time."""
import argparse
from collections import Counter
import json
from pathlib import Path

import httpx

from .behaviour_model import Model
from .coverage import ROOT as SAMPLE, read
from .coverage_luna import redact
from .coverage_quality import normalize, url_key
from .monid import save
from .research_queries import MARKETS
from .semantic import digest, object_schema

ROOT = Path('.worldview/behaviours')
ARMS = ('baseline','extra','social')
TYPES = ('action','friction','request')
STRING = {'type':'string'}

DISCOVER = """Find up to 4 distinct repeated concrete customer behaviours within this ONE sample.
Use the original-language excerpts. Each number is a thread, with a parent followed by separate replies.
Require explicit support in at least TWO different thread numbers. One long thread counts once.
Prefer revealing actions, choices, compromises or workarounds over generic interest or sentiment.
action: customers describe actually doing something. friction: customers personally encounter a specific obstacle.
request: customers explicitly seek the same specific constraint or combination of features. A request is never an action.
Use independent consumer voices only. Exclude lists, promotions, sales copy, generic advice, organizers,
third-party speculation, or assumptions from what is offered. Multiple mentions of the same venue alone do not count.
Find the narrowest meaningful common action each cited source states. Do not combine different reasons,
generalize to a population, or infer causes. No vague themes or disjunctions. Avoid duplicate patterns.
Write one short plain English claim per pattern, starting with a verb, no names or identifiers.
Give 2 to 6 strongest supporting thread numbers, most direct first. Return an empty array if nothing qualifies.
"""
VERIFY = """Audit each numbered test independently against the one supplied thread for this topic.
The first passage is the parent, subsequent passages are separate replies. Use the parent only as context for a reply.
Require one consumer passage to explicitly establish ALL parts of the claim, including any reason or constraint.
For action require actual use or participation. For friction require a personally experienced problem.
For request require an explicit personal search or requirement. No inference from a question to a behaviour.
Reject a mere mention, suggestion, guide, business post, organizer, advertisement, secondhand report,
or related but different activity. Reject broad labels or ungrounded inferences. If unclear, reject.
Give a single decisive short verbatim continuous quote in its ORIGINAL language from that passage (no ellipsis added).
Use an empty quote on rejection. Return a verdict for every test.
"""


def cells(sample, topics):
    """Use the unlabelled sample. Do not import prior judgments or issue new searches."""
    for topic in topics:
        for market in MARKETS:
            rows = []
            seen = set()
            for arm in ARMS:
                for key,row in sample[arm].items():
                    if key.split('-')[0]!=topic or row['market']!=market:
                        continue
                    canonical = url_key(row['url'])
                    if canonical in seen:
                        continue
                    seen.add(canonical)
                    rows.append(dict(row,arm=arm))
            yield topic,market,rows


def passages(row):
    return [redact(s) for s in [row['text'],*row['comments']]]


def discover(model, rows):
    if len(rows)<2:
        return []
    schema = object_schema(patterns=dict(type='array',maxItems=4,items=object_schema(
        kind=dict(type='string',enum=list(TYPES)),claim=STRING,
        ids=dict(type='array',minItems=2,maxItems=6,
                 items=dict(type='integer',minimum=1,maximum=len(rows))))))
    data = dict(topic=rows[0]['subject'],threads={str(i):passages(r) for i,r in enumerate(rows,1)})
    output = model('discover',DISCOVER+json.dumps(data,ensure_ascii=False),schema,850)
    proposals = []
    for item in output['patterns']:
        ids = list(dict.fromkeys(item['ids']))
        if (item['kind'] not in TYPES or not item['claim'].strip() or len(ids)<2
                or any(type(i)!=int or not 1<=i<=len(rows) for i in ids)):
            continue
        proposals.append(dict(item,ids=ids))
    return proposals


EXTRACT = """Translate concrete consumer signals into compact English notes. Go thread by thread, including
titles and replies. First passage is parent, later passages separate replies. Output one note per relevant
thread (max 32 words each). Preserve numbers, time, tradeoffs and practical constraints. Separate
different voices with a slash. Include actions actually taken, firsthand observations and evaluations,
personal obstacles, and specific constraints sought in user questions (mark as SEEK, never as use).
Capture search intent in question titles even when the snippet is a reply. Mark unsolicited advice
as ADVICE if included for context. Skip generic requests for a place or group if no specific detail,
bare suggestions, directories, operator claims, promotions, news, unrelated or unclear text.
No inferences and no attempt to find trends. Return [] for no relevant notes.
"""
GROUP = """Compare these customer notes for ONE topic in ONE market. Find repeated concrete signals.
Look for a common constraint across different details, a repeated workaround, a specific way of
evaluating options, or a repeated problem. Generalize only to the most specific shared fact.
Each claim must independently fit two to four different thread numbers. Prefer actual behaviours.
Consider overlaps across languages and across different venues. Exclude mere topic, city, or venue
matches, lists, marketing, generic praise and ADVICE. Distinguish questions from actions.
Use action for actual choices or routines, friction for personally encountered problems,
evaluation for customers explicitly judging the same concrete attribute from experience,
observation for witnessed conduct, request for a specific constraint explicitly sought by users.
Each source must fit the same kind. Do not combine attributes only one mentions.
Write a single short English claim starting with a verb and no names. Output up to 4 distinct
candidate overlaps worth checking against the originals. Empty is valid.
"""
CHECK = """Decide each test independently. Given [kind, claim, thread], does one original passage
in the thread directly establish the entire claim for this topic? Require only what is stated
in the claim, no extra constraints. First passage includes title and excerpt, rest are separate replies.
An explicit user question in the title counts for request even when the snippet contains an answer.
For request require a user seeking a specific constraint, never infer one from an offer or advice.
For action require actual participation/use. For friction require personal difficulty. For observation
require witnessed conduct. For evaluation require a customer judging a concrete detail from experience.
Do not use guides, ads, operator copy, hypothetical advice or third-party speculation. Do not join voices.
Choose direct only for clear support. Quote the shortest decisive verbatim continuous span in the
ORIGINAL language with at least 6 letters, or empty for rejection. No ellipses added.
"""
KINDS = (*TYPES,'evaluation','observation')
PAIR = """You are a high-recall retrieval step. Pair up two thread IDs at a time based on the
most interesting specific overlap. Each record has an original title or opening, sometimes with
English notes describing separate voices in that thread. A later auditor will reject weak matches.
First compare explicit user questions with one another. Compare actual experiences with one another.
Compare what customers assess or observe. Varying details may illustrate a narrower shared need.
For each promising pair give the minimum common concrete fact that could be verified for BOTH.
Strip away extra details specific to just one source. Use a short English verb phrase.
kind=request (two users seek a common constraint), action (two people do something similar),
evaluation (two users judge a specific feature), observation (two people witness similar conduct),
friction (two encounter a similar barrier). Stay within the given topic. Avoid generic interest,
mere locations and brands. Retrieve the 3 best candidate pairs to investigate even if uncertain.
"""


def staged(model,rows,pair=False):
    if len(rows)<2:
        return []
    ids = dict(type='integer',minimum=1,maximum=len(rows))
    schema = object_schema(notes=dict(type='array',maxItems=len(rows),items=object_schema(id=ids,note=STRING)))
    data = dict(topic=rows[0]['subject'],threads={str(i):passages(r) for i,r in enumerate(rows,1)})
    notes = model('extract',EXTRACT+json.dumps(data,ensure_ascii=False),schema,1550)['notes']
    indexed = {n['id']:n['note'] for n in notes if type(n['id'])==int and 1<=n['id']<=len(rows)}
    if pair:
        indexed = {i:[passages(r)[0][:100],indexed.get(i,'')] for i,r in enumerate(rows,1)
                   if i in indexed or r['source'] in ('reddit','tiktok','instagram','youtube')}
    if len(indexed)<2:
        return []
    schema = object_schema(patterns=dict(type='array',maxItems=3 if pair else 4,items=object_schema(
        kind=dict(type='string',enum=list(KINDS)),claim=STRING,
        ids=dict(type='array',minItems=2,maxItems=2 if pair else 4,items=ids))))
    prompt = (PAIR if pair else GROUP)+json.dumps(dict(topic=rows[0]['subject'],notes=indexed),ensure_ascii=False)
    proposals = model('group',prompt,schema,780)['patterns']
    return [dict(p,ids=list(dict.fromkeys(p['ids']))) for p in proposals
            if p['kind'] in KINDS and p['claim'].strip() and len(set(p['ids']))>=2
            and all(type(i)==int and i in indexed for i in p['ids'])]


def verify(model, rows, proposals, instructions=VERIFY):
    tests = {}
    for n,claim in enumerate(proposals):
        for i in claim['ids']:
            tests[f'p{n}t{i}'] = [claim['kind'],claim['claim'],passages(rows[i-1])]
    if not tests:
        return {}
    verdict = object_schema(decision=dict(type='string',enum=['direct','partial','wrong_voice','unrelated']),
                            quote=STRING)
    schema = object_schema(**{k:verdict for k in tests})
    data = dict(topic=rows[0]['subject'],tests=tests)
    votes = model('verify',instructions+json.dumps(data,ensure_ascii=False),schema,160+110*len(tests))
    if set(votes)!=set(tests):
        raise ValueError('Incomplete verification')
    return votes


def evaluate(rows, proposals, votes):
    results = []
    for n,p in enumerate(proposals):
        evidence, rejected = [], Counter()
        seen = set()
        for i in p['ids']:
            row = rows[i-1]
            vote = votes[f'p{n}t{i}']
            if vote['decision']!='direct':
                rejected[vote['decision']] += 1
                continue
            quote = vote['quote'].strip()
            matches = [j for j,s in enumerate(passages(row)) if quote in s]
            if (len(normalize(quote))<6 or not matches or '[redacted]' in quote
                    or '[number]' in quote):
                rejected['unmatched_quote'] += 1
                continue
            if normalize(quote) in seen:
                rejected['repeated_quote'] += 1
                continue
            seen.add(normalize(quote))
            evidence.append(dict(url=row['url'],channel=row['source'],arm=row['arm'],
                                 passage=matches[0],quote=quote))
        channels = sorted({e['channel'] for e in evidence})
        status = 'insufficient'
        if len(evidence)>=2:
            status = 'multi-channel' if len(channels)>=2 else 'single-channel'
        results.append(dict(kind=p['kind'],claim=p['claim'],status=status,channels=channels,
                            evidence=evidence,rejections=dict(rejected)))
    return results


OVERLAP = """You are the final evidence editor. For EACH supplied pair of threads A and B, look
for ONE practical detail customers explicitly share. Excerpts in each array are separate voices,
parent title/snippet first. Ignore advice and promotions. Do not combine voices or assume motivations.
First copy a short decisive continuous quote from each in its original language (6+ letters).
Use the literal intersection of the two quotes for a minimal English finding. Require the same
specific action, evaluation of a feature, experienced difficulty, witnessed conduct, or search
constraint on both sides. Explicit question titles are requests even if answers follow.
Never turn a request into actual use. If the only shared detail is the topic, place, brand,
attending a named event, generic search, or if either side lacks direct evidence, use 'none'
and leave claim and quotes empty. Treat each pair separately. Phrase the shared detail as a short
verb phrase in plain English. Do not infer purpose, frequency, nationality or broader trends.
"""


def overlap(model,rows,candidates):
    if not candidates:
        return []
    pairs = {f'p{i}':p['ids'] for i,p in enumerate(candidates)}
    data = dict(topic=rows[0]['subject'],
                threads={str(i):passages(rows[i-1]) for i in sorted({x for ids in pairs.values() for x in ids})},
                pairs=pairs)
    item = object_schema(a=STRING,b=STRING,kind=dict(type='string',enum=[*KINDS,'none']),claim=STRING)
    schema = object_schema(**{k:item for k in pairs})
    output = model('overlap',OVERLAP+json.dumps(data,ensure_ascii=False),schema,130+210*len(pairs))
    if set(output)!=set(pairs):
        raise ValueError('Incomplete pair audit')
    results = []
    for key,ids in pairs.items():
        answer = output[key]
        if answer['kind']=='none' or not answer['claim'].strip():
            results.append(dict(kind='none',claim='',status='insufficient',channels=[],
                                evidence=[],rejections={'no_shared_detail':1}))
            continue
        if answer['kind'] not in KINDS or len(ids)!=2:
            raise ValueError('Invalid pair')
        votes = {f'p0t{i}':dict(decision='direct',quote=answer[side]) for i,side in zip(ids,'ab')}
        results.extend(evaluate(rows,[dict(kind=answer['kind'],claim=answer['claim'],ids=ids)],votes))
    return results


EDIT = """Audit each candidate separately. Compare A and B against the proposed shared detail.
Read the original words: a question title counts as a request; answers do not prove the asker acted.
For each side copy the most relevant short verbatim continuous span of at least 6 letters in the
original language. If both support a SPECIFIC practical detail, give the smallest shared English claim,
dropping unshared details. Stay with the proposed kind and subject. Require two customers, not ads,
advice, mere listings or what venues provide. For action require actual use on both sides. For
evaluation require two customers judging the same attribute. Requests require a specific shared
constraint beyond geography. For observations require two accounts of witnessed conduct.
Reject generic praise, a shared place or event name, mere participation, or a mix of intent and action.
If no specific shared detail remains, return empty claim. Never infer purpose from a feature.
"""


def edit(model,rows,candidates,votes):
    if not candidates:
        return []
    # Keep the title even if the initial judge picked the wrong sentence. Include a
    # reply only if the earlier check located it in this exact thread.
    data = {}
    for n,p in enumerate(candidates):
        refs = [votes[f'p{n}t{i}'] for i in p['ids']]
        if not any(v['decision']=='direct' for v in refs):
            continue
        pair = dict(kind=p['kind'],candidate=p['claim'])
        for side,i,v in zip('ab',p['ids'],refs):
            parent,*comments = passages(rows[i-1])
            pair[side] = [parent]+[s for s in comments if v['quote'] and v['quote'] in s][:1]
        data[f'p{n}'] = pair
    item = object_schema(a=STRING,b=STRING,claim=STRING)
    schema = object_schema(**{k:item for k in data})
    prompt = EDIT+json.dumps(dict(topic=rows[0]['subject'],pairs=data),ensure_ascii=False)
    response = model('edit',prompt,schema,120+175*len(data)) if data else {}
    if set(response)!=set(data):
        raise ValueError('Incomplete evidence audit')
    results = []
    for n,p in enumerate(candidates):
        answer = response.get(f'p{n}')
        if not answer or not answer['claim'].strip():
            results.append(dict(kind=p['kind'],claim='',status='insufficient',channels=[],
                                evidence=[],rejections={'unsupported':1}))
            continue
        checked = {f'p0t{i}':dict(decision='direct',quote=answer[side]) for i,side in zip(p['ids'],'ab')}
        results.extend(evaluate(rows,[dict(p,claim=answer['claim'])],checked))
    return results


CONFIRM = """Check each lead against the original passages. Search the other discussions too.
Find two distinct threads sharing ONE concrete constraint or practice beyond topic and location.
Return the two best supporting numbers and a short EXACT continuous quote from each in its own
language, at least 6 letters. Either thread may be replaced with stronger support in this sample.
Stay on this lead. Ask whether each quote, on its own, establishes the full shared claim.
Narrow or soften overstatements to the actual common detail. Keep the original kind.
Only user questions for requests, personally reported experience for actions and evaluations,
eyewitness descriptions for observations. Exclude what businesses offer and unsolicited advice.
Exclude a shared city, a name, generic interest and vague praise. Where the commonality is only
location or topic, use grade generic. Where a specific shared detail is unsupported, use grade weak.
Only grade specific can pass. For that grade write a precise short English finding and the exact
shared practical detail with all names and locations removed. Otherwise leave claim and detail empty.
"""


def confirm(model,rows,patterns,*,retrieved=None,trace=None):
    leads = {f'p{i}':p for i,p in enumerate(patterns) if p['status']!='insufficient'}
    if not leads:
        return []
    selected = {e['url'] for p in leads.values() for e in p['evidence']}
    channels = {e['channel'] for p in leads.values() for e in p['evidence']}
    threads = {}
    for i,row in enumerate(rows,1):
        eligible = row['source'] in channels if retrieved is None else row['url'] in retrieved
        if row['url'] not in selected and not eligible:
            continue
        parent,*comments = passages(row)
        quoted = {e['passage'] for p in leads.values() for e in p['evidence'] if e['url']==row['url']}
        if retrieved is not None:
            quoted.update(retrieved.get(row['url'],()))
        threads[i] = [parent]+[s for j,s in enumerate(comments,1) if j in quoted or j<=2]
    data = dict(topic=rows[0]['subject'],threads=threads,
                leads={k:[p['kind'],p['claim']] for k,p in leads.items()})
    index = dict(type='integer',enum=list(threads))
    check = object_schema(first=index,a=STRING,second=index,b=STRING,
                          grade=dict(type='string',enum=['generic','weak','specific']),
                          detail=STRING,claim=STRING)
    schema = object_schema(**{k:check for k in leads})
    prompt = CONFIRM+json.dumps(data,ensure_ascii=False)
    output = model('confirm',prompt,schema,100+220*len(leads))
    if set(output)!=set(leads):
        raise ValueError('Incomplete confirmation')
    confirmed = []
    for k,p in leads.items():
        v = output[k]
        if trace is not None:
            trace[int(k[1:])] = dict(grade=v['grade'],result=None)
        ids = [v['first'],v['second']]
        if (v['grade']!='specific' or not v['detail'].strip() or not v['claim'].strip()
                or len(set(ids))!=2 or any(type(i)!=int or i not in threads for i in ids)
                or not any(rows[i-1]['url'] in {e['url'] for e in p['evidence']} for i in ids)):
            continue
        candidate = dict(kind=p['kind'],claim=v['claim'],ids=ids)
        votes = {f'p0t{i}':dict(decision='direct',quote=v[side]) for i,side in zip(ids,'ab')}
        result, = evaluate(rows,[candidate],votes)
        if result['status']!='insufficient' and all(
                any(v[side] in s for s in threads[i]) for i,side in zip(ids,'ab')):
            confirmed.append(result)
            if trace is not None:
                trace[int(k[1:])]['result'] = result
    return confirmed


ISOLATE = """Read two customer threads independently. For each, identify the user's concrete
constraint, action or experience and quote a short exact original continuous span (6+ letters).
In a request use ONLY the question/title, never an answer. Separate user voices. Ignore ads.
Compare the two. Preserve specifics in each note, but in the finding state ONLY the shared
practical detail established by both quotes. Keep the given kind. If the shared detail is
only the topic, city, event or generic approval, grade generic. If one side lacks support
or voices differ, grade weak. Otherwise grade specific. Only specific gets a finding.
Write all except quotes in English. Do not infer subsequent actions or motives.
"""


def isolate(model,rows,patterns):
    index = {r['url']:i for i,r in enumerate(rows,1)}
    side = object_schema(note=STRING,quote=STRING)
    schema = object_schema(a=side,b=side,grade=dict(type='string',enum=['weak','generic','specific']),
                           finding=STRING)
    results = []
    for p in patterns:
        if p['status']=='insufficient':
            continue
        refs = p['evidence']
        ids = [index[e['url']] for e in refs]
        texts = [passages(rows[i-1])[e['passage']] for i,e in zip(ids,refs)]
        data = dict(topic=rows[0]['subject'],kind=p['kind'],a=texts[0],b=texts[1])
        v = model('isolate',ISOLATE+json.dumps(data,ensure_ascii=False),schema,330)
        if v['grade']!='specific' or not v['finding'].strip():
            continue
        checks = {f'p0t{i}':dict(decision='direct',quote=v[side]['quote']) for i,side in zip(ids,'ab')}
        result, = evaluate(rows,[dict(kind=p['kind'],claim=v['finding'],ids=ids)],checks)
        if result['status']!='insufficient' and all(
                v[s]['quote'] in text for s,text in zip('ab',texts)):
            results.append(result)
    return results


def agreement(standalone, expanded):
    """Agreement on source pair and kind only. Keep both wordings for audit."""
    def key(p):
        return p['kind'],tuple(sorted(url_key(e['url']) for e in p['evidence']))
    comparisons = {key(p):p for p in expanded}
    results = []
    for pattern in standalone:
        other = comparisons.pop(key(pattern),None)
        if other is None:
            continue
        # They may highlight different text within a thread. Do not treat two
        # model passes as distinct sources, or their wording as verified facts.
        results.append(dict(pattern,secondReading=other['claim'],secondEvidence=other['evidence']))
    return results


VARIANTS = ('direct','staged','pairs','overlap','edit','confirm','isolate','agreement')


def run(model, sample, topics, variant='agreement'):
    report = {}
    for topic,market,rows in cells(sample,topics):
        candidates = discover(model,rows) if variant=='direct' else staged(model,rows,variant!='staged')
        if variant=='overlap':
            patterns = overlap(model,rows,candidates)
        else:
            votes = verify(model,rows,candidates,VERIFY if variant=='direct' else CHECK)
            patterns = (edit(model,rows,candidates,votes) if variant in ('edit','confirm','isolate','agreement')
                        else evaluate(rows,candidates,votes))
            if variant=='confirm':
                patterns = confirm(model,rows,patterns)
            if variant=='isolate':
                patterns = isolate(model,rows,patterns)
            if variant=='agreement':
                patterns = agreement(isolate(model,rows,patterns),confirm(model,rows,patterns))
        key = topic+'-'+market
        report[key] = dict(threads=len(rows),replies=sum(len(r['comments']) for r in rows),
                           proposed=len(candidates),
                           fingerprint=digest(rows),patterns=patterns)
        print(key,len(candidates),'proposals',sum(p['status']!='insufficient' for p in patterns),
              'retained',model.usage()['estimatedUSD'],'USD',flush=True)
    return dict(variant=variant,cells=report,usage=model.usage())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true',help='Allow billable Luna calls for cache misses')
    parser.add_argument('--topics',nargs='+',default=['coworking','running'])
    parser.add_argument('--variant',choices=VARIANTS,default='agreement')
    args = parser.parse_args()
    sample = read(SAMPLE/'sample.json')
    if set(args.topics)-{k.split('-')[0] for k in sample['baseline']}:
        parser.error('Unknown topic')
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        model = Model(client,ROOT/'calls',args.live)
        result = run(model,sample,args.topics,args.variant)
        save(ROOT/(args.variant+'.json'),result)
        for key,cell in result['cells'].items():
            for p in cell['patterns']:
                if p['status']!='insufficient':
                    print(key,p['kind'],p['status'],p['claim'])
                    for e in p['evidence']:
                        print(' ',e['url'])
        print(result['usage'])


if __name__=='__main__':
    main()
