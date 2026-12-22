import json

import pytest

from collector import coverage, coverage_collect as collect, coverage_quality as q


def example(url,market='JP',**kw):
    return dict(dict(subject='test subject',market=market,source='web',url=url,
                     text='A listing for a particular test',comments=[]),**kw)


def test_search_grid_and_literal_filters():
    cfg = coverage.config()
    with collect.trial.inputs(collect.trial.frozen_config()):
        jobs = list(collect.searches(cfg))
        assert len(jobs)==len({(t,i,s.market) for t,i,s in jobs})==90
        assert len({json.dumps(s.web(),sort_keys=True) for _,_,s in jobs})==90
        assert {s.language for _,_,s in jobs}=={'en','id','th','ko','ja'}
        for t,i,s in jobs:
            assert s.subject == collect.rs.TOPICS[t][1][0][0]
            assert s.web()['location']==s.market


def test_deduplicate_before_comments_and_preserve_original():
    dup = q.Dedup()
    text = 'A sufficiently detailed example about a service, including a unique observation. '*2
    item = example('https://www.a.com/?id=2&utm_source=ig',text=text,
                   comments=['Thank you!', 'thank YOU', text, 'A different reply.'])
    assert dup.accept(item)['comments']==['Thank you!','A different reply.']
    assert len(item['comments'])==4
    assert dup.accept(example('http://a.com?id=2','TH')) is None
    assert dup.accept(example('https://mirror.com',text=text+'test')) is None
    assert dup.accept(example('https://a.com?id=3'))
    assert dup.dropped=={'reply':2,'url':1,'nearCopy':1}


def test_score_concrete_discussion_once_per_thread():
    rows = [example('a',codes=['DN','DC','DW'],source='reddit'),
            example('b',codes=['LN','DF'],source='reddit'),
            example('c',codes=['PN']),example('d',codes=['EN'])]
    value = coverage.profile(rows)
    assert value['useful']==2 and value['replyOnly']==2 and value['usefulReplies']==3
    minimum = dict(usefulThreads=3,channels=2)
    assert not coverage.passes(value,minimum)
    assert not coverage.passes(coverage.profile(rows+[rows[0]]),minimum)
    assert coverage.passes(coverage.profile(rows+[example('e',codes=['DC'])]),minimum)


def test_comment_cap_is_per_market_and_topic():
    rows = {'a':example('a',source='youtube'), 'b':example('b',source='reddit'),
            'c':example('c','SG',source='instagram'), 'd':example('d','SG',source='web'),
            'e':example('e','SG',source='reddit',subject='another')}
    assert set(collect.threads(rows,1))=={'b','c','e'}


def test_fail_closed_on_missing_search(tmp_path,monkeypatch):
    monkeypatch.setattr(collect,'CACHE',tmp_path)
    with collect.trial.inputs(collect.trial.frozen_config()):
        with pytest.raises(ValueError,match='Missing cached search'):
            collect.read_results(coverage.config())


def test_untrusted_output_cannot_change_label_set(tmp_path,monkeypatch):
    monkeypatch.setattr(q.sem,'generate',lambda *args,**kwargs: {'0':'not a label'})
    with pytest.raises(ValueError,match='classification'):
        q.classify({'a':example('a')},tmp_path/'unused.json')


def test_remote_classification_is_opt_in_and_removes_contact_fields(monkeypatch,tmp_path):
    from collector import coverage_luna
    monkeypatch.setattr(q,'ROOT',tmp_path)
    text = 'Try @testperson at a@b.net, +65 8123 4567, u/Sample or https://example.org'
    body = coverage_luna.request([('private-url',0,['topic',text])])
    assert not body['store'] and body['reasoning']['effort']=='none'
    for forbidden in ['testperson','a@b.net','8123','u/Sample','example.org','private-url']:
        assert forbidden not in body['input']
    with pytest.raises(RuntimeError,match='Missing coverage'):
        coverage_luna.score({'baseline':{'a':example('a')}})


def test_social_repeats_local_experience_queries_on_restricted_domains_only():
    cfg = coverage.config()
    with collect.trial.inputs(collect.trial.frozen_config()):
        jobs = list(collect.requests(cfg,True))
        assert len(jobs)==30
        for topic,intent,q,params in jobs:
            assert intent=='experience'
            assert params['query']==q.term
            assert set(params['include_domains'].split(','))=={s+'.com' for s in collect.SOCIAL}


def test_review_separates_model_misses_from_matched_comparison():
    from collector import coverage_review
    from collector.semantic import digest
    cases = [('baseline','DC'),('baseline','DN'),('extra','DC'),('extra','DN'),
             ('social','DW'),('social','DF')]
    rows = [example(str(i), key=str(i), arm=arm, codes=[code],
                    source='reddit' if arm=='social' else 'web')
            for i,(arm,code) in enumerate(cases)]
    screening = dict(rejectedModelCandidates={'2':'off topic'}, additionalMisses=['3'],
                     predictions=digest([{k:r[k] for k in ('key','arm','codes')} for r in rows]))
    reviewed = coverage_review.review(rows,dict(items=[]),screening)
    assert [r['review'] for r in reviewed]==[
        'confirmed','unreviewed','excluded','missed','confirmed','confirmed']
    stats = coverage_review.aggregate(reviewed,coverage.config())
    assert not stats['afterWeb']['coverageMet']
    assert stats['combined']==dict(confirmed=3,coverageMet=True,missed=1,unreviewed=1)
    rows[0]['codes'] = ['DN']
    with pytest.raises(ValueError,match='Predictions differ'):
        coverage_review.review(rows,dict(items=[]),screening)


def test_resuming_luna_counts_previous_spend_before_network(monkeypatch,tmp_path):
    from collector import coverage_luna
    monkeypatch.setattr(q,'ROOT',tmp_path)
    cache = tmp_path/'luna'
    cache.mkdir()
    (cache/'old.json').write_text('{"usage":{}}')
    monkeypatch.setattr(coverage_luna.luna,'price',lambda usage: coverage_luna.luna.LIMIT)
    monkeypatch.setattr(coverage_luna.httpx.Client,'post',lambda *a,**kw: pytest.fail('network'))
    with pytest.raises(RuntimeError,match='limit reached'):
        coverage_luna.score({'baseline':{'a':example('a')}},live=True)
