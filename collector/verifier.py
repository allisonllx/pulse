"""Three independent judgments for a pair of cited examples. No generation of claims."""
import json

from .semantic import object_schema

INSTRUCTIONS = {
    'support': """Does the single passage explicitly support EVERY detail of the claim?
A faithful paraphrase or translation is fine. Preserve subject, scope, qualifications,
quantities, uncertainty and negation. A question or request cannot prove an offer.
Missing, unclear or contradicted details mean false. Use only this passage.""",
    'comparable': """Do BOTH examples directly answer the same specific practical question
as written? Assume their facts are accurate. Each must supply the requested information
on the same dimension. They may use different methods. Shared topic alone is insufficient.
Reject unsupported premises, a false either/or and mismatched attributes.""",
    'interesting': """Assume both examples are true and comparable. Is the DIFFERENCE
a non-obvious practical insight for a reader? Look for a workaround, changed constraint,
or meaningful trade-off that could change how someone acts. A new name, superficial
variation, ordinary price difference or restatement of the topic is not enough.
Judge the difference itself, never the style of the question.""",
}


def classify(stage, fields, infer):
    """One question per context. The backend never sees gold labels or earlier votes."""
    keys = ('passage','claim') if stage=='support' else ('question','first','second')
    data = {key:fields[key] for key in keys}
    prompt = (INSTRUCTIONS[stage]+'\nAnswer with one boolean named yes.\n'
              +json.dumps(data, ensure_ascii=False))
    result = infer('verify_'+stage, prompt, object_schema(yes={'type':'boolean'}), limit=24)
    if not isinstance(result,dict) or type(result.get('yes')) is not bool:
        raise ValueError('Invalid verifier response')
    return result['yes']


def assess(draft, pool, infer):
    """Keep all votes for diagnosis, even when one stage already vetoes the pair."""
    votes = {}
    for name in ('left','right'):
        side = draft[name]
        fields = dict(passage=pool[side['id']],claim=side['fact'])
        votes[name] = classify('support',fields,infer)
    pair = dict(question=draft['question'],first=draft['left']['fact'],second=draft['right']['fact'])
    for stage in ('comparable','interesting'):
        votes[stage] = classify(stage,pair,infer)
    failed = [key for key, passed in votes.items() if not passed]
    return dict(votes=votes, rejection=('failed: '+', '.join(failed)) if failed else None)
