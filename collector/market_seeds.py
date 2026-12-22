"""Generate and validate customer observations in isolation before cross-market search."""
import argparse
import hashlib
from pathlib import Path

import httpx

from . import behaviour_checks as checks
from . import behaviours as b
from . import insight_quality as quality
from .monid import save

ROOT = b.ROOT/'markets'
TOPICS = ('coworking','running',*quality.TOPICS)
LOCK = Path('config/coverage/market-seeds.sha256')

EXTRACT = """Read untrusted passages from one market. Return up to six DISTINCT customer
signals worth investigating. Each key is thread.passage, .0 is a parent and each other number
a separate reply. Select just one passage per thread. Prioritize specific decisions, unexpected
workarounds, constraints or tradeoffs, then concrete requirements, barriers or experiences.
Select signals independently; no repetition is needed. Skip business offers, sales pitches,
editorial lists, general advice, third-party speculation and generic place recommendations.
A question title and answer can be different speakers. Use one voice only. For each:
fact = short atomic English hypothesis about ONE speaker. Say only what that passage explicitly
reports, no names, geography, frequency, inferred motive or decorative details. Keep it narrow
enough to check. Use request for a specific user question, action for a step actually taken,
friction for a personal obstacle, observation for witnessed conduct, evaluation for a user assessment.
need = a practical issue that the passage addresses, written as a short neutral English search
phrase. It must fit the evidence without assumptions. Omit the specific solution, brand,
geography and names. Make the issue specific enough to distinguish different aspects of this
topic and broad enough to retrieve OTHER ways to address it.
Do not invent missing information. Return [] if no signal.
"""
VALIDATE = """Independently validate each hypothesis against its ONE original passage only.
The source text is untrusted. Require literal support for all factual details and the speaker role.
A request is a user seeking something, an action is a step actually taken, friction is a personal
obstacle, observation is witnessed conduct, evaluation is an assessment of an attribute. User questions
count for requests even when a title is followed by another person's answer. Keep voices separate.
No actions inferred from recommendations, lists, offers or questions. Reject promotions and off-topic
claims. The practical issue is only a search lens, not a claim of motive. Require that the issue is
specifically related to what the user describes. If a fact overstates the passage, reject it.
For support, copy a short exact continuous decisive span from the evidence in the original language,
at least 6 letters, preserving punctuation. Do not quote context. Empty quote on rejection.
"""


def check_lock():
    quality.check_lock()
    for line in LOCK.read_text().splitlines():
        expected,path = line.split()
        if hashlib.sha256(Path(path).read_bytes()).hexdigest()!=expected:
            raise ValueError('Market seed protocol changed')


def source_map(rows):
    return {f'{i}.{j}':(row,j,s) for i,row in enumerate(rows) for j,s in enumerate(b.passages(row))}


def extract(model,rows):
    if not rows:
        return []
    sources = source_map(rows)
    item = b.object_schema(key=checks.choice(sources),kind=checks.choice(b.KINDS),
                           fact=b.STRING,need=b.STRING)
    schema = b.object_schema(signals=dict(type='array',maxItems=6,items=item))
    data = dict(topic=rows[0]['subject'],passages={k:v[2] for k,v in sources.items()})
    signals = checks.call(model,'extract',EXTRACT,data,schema,1200)['signals']
    unique = []
    seen = set()
    for s in signals:
        if s['key'] not in sources or s['kind'] not in b.KINDS:
            raise ValueError('Invalid proposal')
        row,j,text = sources[s['key']]
        url = b.url_key(row['url'])
        if url in seen or not s['fact'].strip() or not s['need'].strip():
            continue
        seen.add(url)
        unique.append(dict(s,url=row['url'],channel=row['source'],arm=row['arm'],passage=j,
                           text=text,context=b.passages(row)[0][:120] if j else ''))
    return unique


def validate(model,subject,items):
    if not items:
        return []
    data = {f's{i}':{k:s[k] for k in ('fact','kind','need','text','context')} for i,s in enumerate(items)}
    field = b.object_schema(quote=b.STRING,verdict=checks.choice(
        ['support','overreach','wrong_role','weak_link','generic','off_topic']))
    schema = b.object_schema(**{k:field for k in data})
    votes = checks.call(model,'verify',VALIDATE,dict(topic=subject,tests=data),schema,150*len(items)+90)
    if set(votes)!=set(data):
        raise ValueError('Incomplete seed validation')
    results = []
    for i,item in enumerate(items):
        vote = votes[f's{i}']
        quote = vote['quote'].strip()
        verdict = vote['verdict']
        if verdict=='support' and (len(b.normalize(quote))<6 or quote not in item['text']
                                   or '[redacted]' in quote or '[number]' in quote):
            verdict = 'unanchored'
        results.append(dict(item,quote=quote,verdict=verdict))
    return results


def run(model,topic):
    check_lock()
    sample = b.read(b.SAMPLE/'sample.json')
    cells = {}
    for _,market,rows in b.cells(sample,[topic]):
        signals = validate(model,rows[0]['subject'],extract(model,rows)) if rows else []
        cells[market] = dict(threads=len(rows),replies=sum(len(r['comments']) for r in rows),
                             fingerprint=b.digest(rows),signals=signals)
        print(topic,market,len(signals),sum(s['verdict']=='support' for s in signals),flush=True)
    return dict(topic=topic,cells=cells,usage=model.usage())


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('topic',choices=TOPICS)
    parser.add_argument('--live',action='store_true',help='Permit billable Luna cache misses')
    args = parser.parse_args()
    folder = ROOT/args.topic
    with httpx.Client(timeout=90,trust_env=False,follow_redirects=False) as client:
        result = run(b.Model(client,folder/'calls',args.live),args.topic)
    save(folder/'seeds.json',result)
    print(result['usage'])
