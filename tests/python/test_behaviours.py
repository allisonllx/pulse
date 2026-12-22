import json

import pytest

from collector import behaviours as b
from collector import behaviour_model as backend


def row(url, text, market='SG', source='web', comments=None):
    return dict(market=market, url='https://example.org/'+url, subject='subject',
                source=source, text=text, comments=comments or [], arm='baseline')


def test_isolate_topics_markets_and_preserve_earliest_thread():
    sample = dict(baseline={'x-SG1':row('1','first'), 'x-JP1':row('2','second','JP'),
                            'y-SG1':row('3','unrelated')},
                  extra={'x-SG-1':row('1?utm_source=new','copy')},
                  social={'x-SG-2':row('4','new')})
    cells = list(b.cells(sample,['x']))
    assert len(cells)==len(b.MARKETS)
    assert [r['text'] for r in cells[0][2]]==['first','new']
    assert [r['text'] for r in cells[1][2]]==['second']
    assert not any(rs for _,_,rs in cells[2:])


def test_extraction_and_matching_hide_review_tags_and_require_distinct_valid_threads():
    rows = [row('a','Hi @person check www.example.com'),row('b','Second text')]
    rows[0]['review'] = 'private-tag'
    def model(stage,prompt,*args):
        for secret in ['private-tag','@person','example.org','www.example.com','baseline']:
            assert secret not in prompt
        if stage=='extract':
            return {'notes':[{'id':1,'note':'first'},{'id':2,'note':'second'}]}
        assert stage=='group'
        return {'patterns':[dict(kind='action',claim='do something',ids=ids)
                            for ids in ([1,1],[1,3],[0,1],[2,1])]}
    assert b.staged(model,rows,True)==[dict(kind='action',claim='do something',ids=[2,1])]
    assert b.staged(None,rows[:1])==[]


def test_single_thread_replies_never_supply_two_sources():
    sample = [row('1','one comment',comments=['I switched twice','I also switched'])]
    assert b.discover(None,sample)==[]
    assert b.verify(None,sample,[])=={}


def test_one_direct_verdict_per_source_and_exact_quotes_required():
    rows = [row('1','I switched twice'),row('2','Question',source='reddit',
                                              comments=['I switched too'])]
    proposal = [dict(kind='action',claim='Switch',ids=[1,2])]
    votes = dict(p0t1=dict(decision='direct',quote='I switched twice'),
                 p0t2=dict(decision='direct',quote='I switched too'))
    result, = b.evaluate(rows,proposal,votes)
    assert result['status']=='multi-channel' and result['evidence'][1]['passage']==1
    rows[0]['source']='reddit'
    assert b.evaluate(rows,proposal,votes)[0]['status']=='single-channel'
    for vote in [dict(decision='partial',quote='I switched too'),
                 dict(decision='direct',quote='I switched elsewhere'),
                 dict(decision='direct',quote='I')]:
        assert b.evaluate(rows,proposal,dict(votes,p0t2=vote))[0]['status']=='insufficient'
    rows[1]['comments']=['I switched twice']
    votes['p0t2']['quote']='I switched twice'
    assert b.evaluate(rows,proposal,votes)[0]['rejections']=={'repeated_quote':1}
    with pytest.raises(ValueError,match='Incomplete'):
        b.verify(lambda *a:{},rows,proposal)


def test_no_requests_without_opt_in_or_after_spend_limit(tmp_path):
    model = backend.Model(None,tmp_path)
    with pytest.raises(RuntimeError,match='Missing behaviour cache'):
        model('extract','x',{},200)
    (tmp_path/'past.json').write_text(json.dumps(dict(usage=dict(input_tokens=200000,output_tokens=0))))
    model = backend.Model(None,tmp_path,live=True)
    with pytest.raises(RuntimeError,match='budget'):
        model('extract','x',{},200)
    assert model.usage()['cumulativeEstimatedUSD']==.02


def test_agreement_requires_same_pair_and_kind_even_if_another_thread_is_related():
    a,b_url,c = [dict(url='https://example.org/'+s) for s in 'abc']
    first = dict(kind='request',claim='Ask about timing',evidence=[a,b_url])
    other = dict(first,claim='Ask about times',evidence=[b_url,a])
    assert b.agreement([first],[dict(other,kind='action')])==[]
    assert b.agreement([first],[dict(other,evidence=[a,c])])==[]
    match, = b.agreement([first,first],[other])
    assert match['secondReading']==other['claim']
    assert len(match['evidence'])==2


def test_full_pipeline_uses_unlabelled_text_and_both_checks():
    sample = dict(baseline={'x-SG1':row('first','Can I pay by hour?')},extra={},
                  social={'x-SG-social-1':row('next','Is hourly payment possible?',source='reddit')})
    def model(stage,prompt,schema,limit):
        quotes = ['pay by hour','hourly payment']
        claim = 'Ask about hourly payment.'
        pair = dict(a=quotes[0],b=quotes[1],claim=claim)
        if stage=='extract':
            return dict(notes=[dict(id=i+1,note=q) for i,q in enumerate(quotes)])
        if stage=='group':
            return dict(patterns=[dict(ids=[1,2],kind='request',claim=claim)])
        if stage=='verify':
            return {f'p0t{i+1}':dict(decision='direct',quote=q) for i,q in enumerate(quotes)}
        if stage=='edit':
            return dict(p0=pair)
        if stage=='isolate':
            return dict(grade='specific',finding=claim,a=dict(quote=quotes[0]),b=dict(quote=quotes[1]))
        assert stage=='confirm'
        return dict(p0=dict(pair,grade='specific',detail='hourly',first=1,second=2))
    model.usage = lambda:dict(estimatedUSD=0)
    result = b.run(model,sample,['x'])
    lead, = result['cells']['x-SG']['patterns']
    assert lead['kind']=='request' and lead['status']=='multi-channel'
    assert all(not cell['patterns'] for k,cell in result['cells'].items() if k!='x-SG')


def test_local_search_never_counts_seed_threads_as_new(monkeypatch):
    import numpy as np
    from collector import behaviour_audit as audit
    sample = dict(baseline={'x-SG'+str(i):row(str(i),'text',comments=['same']) for i in range(3)},
                  extra={},social={})
    screened = dict(cells={})
    for topic,market,rows in b.cells(sample,['x']):
        patterns = []
        if rows:
            patterns = [dict(status='single-channel',claim='lead',evidence=rows[:2])]
        screened['cells'][topic+'-'+market] = dict(fingerprint=b.digest(rows),patterns=patterns)
    monkeypatch.setattr(audit.semantic,'embed',lambda texts:np.ones((len(texts),2)))
    result, = audit.search(sample,screened)
    assert [x['url'] for x in result['retrieved']]==['https://example.org/2']
