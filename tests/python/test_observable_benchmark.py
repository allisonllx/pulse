import pytest

from collector import observable_facts as facts, observable_audit as audit
from collector import observable_patterns as patterns, observable_ideas as ideas
from collector import observable_benchmark as benchmark


def source(post, name, text, market='SG'):
    return dict(channel='reddit',url=f'https://www.reddit.com/r/asksingapore/comments/{post}',
                account=name,text=text,market=market,subject='workspaces',segment='reply',
                passage=1,start=0,supplement=False)


def test_discovery_needs_exact_anchor_and_another_vote():
    bank = {'x':source('abc',1,'I changed my work schedule.')}
    calls = []
    def model(stage, *args):
        calls.append(stage)
        if stage=='verify':
            return dict(accepted=[])
        return dict(items=[dict(id='0',quote='I changed my work schedule.',fact='Worked later')])
    assert facts.extract(model, bank, {'0':'x'}) == ([],1)
    assert calls==['extract','verify']
    assert facts.extract(lambda *args:dict(items=[dict(id='0',quote='fake evidence',fact='x')]),
                         bank,{'0':'x'}) == ([],1)


def test_no_country_from_search_label_alone():
    p = source('abc',1,'I changed my work schedule.')
    p['url'] = 'https://www.reddit.com/r/work/comments/abc'
    assert audit.basis(p)=='unknown'
    p['text'] += ' In Singapore.'
    assert audit.basis(p)=='explicit place'


def test_reply_beats_translated_preview_and_embedded_ratings_are_excluded():
    p = source('abc',1,'I ran with the club.')
    bank = dict(a=p, b=dict(p,segment='excerpt',text='translated'), c=dict(p,channel='web',text='⭐⭐⭐⭐⭐'))
    assert list(audit.unique(bank,{i:dict(key=i) for i in bank}))==['a']


def test_independence_rejects_same_account_thread_platform_mismatch_and_copies():
    x = source('abc',1,'I took the train to the coworking office')
    y = source('def',2,'I caught the subway when I needed a desk')
    assert patterns.independent(x,y)
    for patch in (dict(account=1),dict(account=None),dict(url=x['url']+'/slug'),
                  dict(channel='tiktok'),dict(text=x['text']+'!')):
        assert not patterns.independent(x,dict(y,**patch))


def test_recurrence_needs_two_independently_verified_supporters():
    ps = dict(a=source('abc',1,'I took the train to the coworking office'),
              b=source('def',2,'I caught the subway when I needed a desk'))
    items = {i:dict(fact=p['text'],location='local community') for i,p in ps.items()}
    accepted = ['a']
    def model(stage,*args):
        if stage=='group':
            return dict(groups=[dict(action='Used rail to reach a workspace',members=['a','b'],exceptions=[])])
        return dict(accepted=accepted)
    assert not patterns.patterns(model,items,ps)
    accepted.append('b')
    assert patterns.patterns(model,items,ps)==[dict(action='Used rail to reach a workspace',
                                                 members=['a','b'],scope='SG',possibleExceptions=[])]


def test_same_thread_can_generate_question_only_with_distinct_accounts():
    ps = dict(a=source('abc',1,'I travel by bus'),b=source('abc',1,'I prefer trains'))
    items = {i:dict(fact=p['text'],location='local community') for i,p in ps.items()}
    def model(stage,*args):
        if stage=='discover':
            return dict(pairs=[dict(left='a',right='b',question='Which option?')])
        return dict(sharedDecision=True,sameRole=True,distinct=True,worthTesting=True,counterexamples=[],caveat='')
    assert not patterns.find_lead(model,items,ps,[],local=False)
    ps['b']['account']=2
    lead=patterns.find_lead(model,items,ps,[],local=False)
    assert lead['sharedThread'] and lead['scope']=='topic only'
    assert not patterns.patterns(model,items,ps)


def test_two_order_grade_uses_weakest_vote():
    vote = dict(grounded=True,discriminating=True,depth=2,value=2,novelty=2)
    with pytest.raises(ValueError):
        ideas.assess([vote])
    assert ideas.assess([vote,vote])['tier']=='standout'
    assert ideas.assess([vote,dict(vote,value=1)])['tier']=='useful'
    assert ideas.assess([vote,dict(vote,grounded=False)])['tier']=='withheld'


def test_escalation_preserves_success_and_caps_at_three():
    results = {t:dict(luna=dict(tier='withheld',scores={'depth':1})) for t in 'abcdef'}
    candidates = {t:dict(lead=dict(patternLinks=0,scope='topic only',sharedThread=True)) for t in results}
    candidates['f']['lead']['patternLinks']=1
    results['a']['luna']['tier']='useful'
    assert ideas.shortlist(results,candidates)==['f','b','c']


def test_country_contrast_requires_two_local_patterns_and_no_counterexamples():
    rows = {'a':dict(market='SG'),'b':dict(market='JP')}
    lead = dict(ids=['a','b'],scope='market-linked',review=dict(counterexamples=[]))
    groups = [dict(scope='SG',members=['a','c']),dict(scope='JP',members=['b','d'])]
    assert not benchmark.contrast_review(groups[:1],lead,rows)
    assert benchmark.contrast_review(groups,lead,rows)
    lead['review']['counterexamples']=['e']
    assert not benchmark.contrast_review(groups,lead,rows)


def test_unknown_market_not_exported_and_offsets_preserved():
    p = dict(source('abc',2,'I took the train'),start=7)
    item = dict(key='a',location='unknown',fact='Used rail',start=2,end=6)
    row = benchmark.observations({'a':p},{'0':item})['0']
    assert row['market'] is None and row['accountResolved']
    assert row['start']==9 and row['end']==13
    assert not {'account','text','quote'} & row.keys()
