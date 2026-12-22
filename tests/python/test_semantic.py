import json

import pytest

from collector import semantic as sem


def records():
    return {
        key: dict(market=key[:2], subject='matcha cafe', source='web', text='private snippet',
                  index=int(key[2:]), comments=['private reply'], url='https://example.org/'+key,
                  baseline=['taste'] if key=='JP0' else [])
        for key in ('SG0','JP0','SG1','KR0')
    }


def test_cluster_dedup_and_thread_votes():
    np = pytest.importorskip('numpy')
    pytest.importorskip('sklearn')
    rows = records()
    parts = [dict(key=k, comment=0) for k in ('SG0','SG1','JP0','SG0','JP0','KR0')]
    v = np.array([[1,0,0],[1,0,0],[.8,.6,0],[.8,-.6,0],[0,0,1],[0,0,1]])
    groups = sem.clusters(rows, parts, v)
    assert len(groups) == 1
    assert groups[0]['markets'] == {'SG':1, 'JP':1}
    assert groups[0]['baselineMissed'] == 1
    assert 'KR0' not in groups[0]['checks']


def test_mask_and_retrieve_one_passage_per_link(monkeypatch):
    np = pytest.importorskip('numpy')
    rows = records()
    rows['JP0']['subject'] = 'glamping'
    assert sem.mask_places('東京 Singapore 서울 coffee') == 'coffee'
    def vectors(texts):
        return np.array([[1,0] if t in ('question','private reply') else [0,1] for t in texts])
    monkeypatch.setattr(sem,'embed',vectors)
    hits = sem.retrieve(rows, {'matcha cafe':'question'})['matcha cafe']
    assert set(hits) == {'SG0','SG1','KR0'}
    assert all(i['comment']==1 for i in hits.values())


def test_drafts_reject_unknown_and_same_market(monkeypatch):
    rows = records()
    ranked = {k:dict(text=r['text'],comment=0) for k,r in rows.items()}
    def draft(k):
        return dict(left={'source':'SG0'},right={'source':k})
    monkeypatch.setattr(sem,'generate',lambda *a,**kw: [draft(k) for k in ('XX1','SG1','JP0')])
    assert sem.synthesize(rows,'question',ranked)==[draft('JP0')]
    assert sem.synthesize(rows,'question',{'SG0':ranked['SG0']})==[]


def test_review_is_private_snapshot_bound_and_counts_links():
    rows = records()
    evidence = [dict(key=k, note='paraphrase', comments=[1]) for k in ('SG0','JP0','SG1')]
    entry = dict(evidence=evidence, headline='one', reading='two', caveat='three', test='four')
    review = dict(input=sem.digest(rows), findings=[entry])
    output = sem.reviewed_comparison(rows, review, {}, [])
    assert 'private' not in json.dumps(output)
    case = output['findings'][0]
    assert case['singleLinkSensitive'] and case['missed']==2 and case['links']==3
    with pytest.raises(ValueError,match='same thread'):
        sem.reviewed_comparison(rows, review | {'findings':[entry | {'evidence': evidence*2}]}, {}, [])
    evidence[1]['counter'] = True
    with pytest.raises(ValueError,match='different markets'):
        sem.reviewed_comparison(rows, review, {}, [])
    evidence[0]['comments'] = [2]
    with pytest.raises(ValueError,match='outside'):
        sem.reviewed_comparison(rows, review, {}, [])
    rows['SG0']['text'] = 'changed'
    with pytest.raises(ValueError,match='different sample'):
        sem.reviewed_comparison(rows, review, {}, [])
