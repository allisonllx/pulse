import json
from unittest.mock import Mock

import pytest

from collector import hypothesis_discovery as h


def row(i):
    return dict(text=f'I did something unusual {i}',comments=['I tried a shortcut.'],subject='test',
                url=f'https://example.org/{i}',source='reddit',arm='baseline',market='SG')


def proposal(key='0.1'):
    return dict(key=key,kind='action',fact='Tried a shortcut.',primary='Take a shorter path.',
                alternative='Try a new way.',counter='Wait in line.')


def test_only_one_passage_needed_and_two_voices_in_a_thread_are_not_independent():
    def model(stage,prompt,schema,limit):
        data = json.loads(prompt.split(h.DISCOVER)[1])
        assert data['passages']['0.1']=='I tried a shortcut.'
        assert 'example.org' not in prompt and 'baseline' not in prompt
        return dict(seeds=[proposal(),proposal('0.0')])
    seed, = h.generate(model,[row(1)])
    assert seed['evidence']==[dict(url=row(1)['url'],passage=1)]
    assert [name for name,_ in h.queries(seed)]==['primary','alternative','counter']
    seed['alternative'] = seed['primary'].lower()
    assert [name for name,_ in h.queries(seed)]==['primary','counter']


def test_unknown_refs_fail_closed():
    with pytest.raises(ValueError,match='key'):
        h.generate(lambda *a:dict(seeds=[proposal('7.7')]),[row(1)])
    assert not h.generate(None,[])


@pytest.mark.parametrize('points,expected',[
    ((0,0,0,0),'ordinary'),((0,1,1,0),'ordinary'),((1,1,1,0),'useful'),
    ((1,2,1,1),'useful'),((2,1,2,2),'useful'),((2,2,1,1),'standout')])
def test_interest_is_not_a_truth_score(points,expected):
    vote = dict(zip(['novelty','specificity','depth','explanation'],points),note='test',supported=True)
    assert h.rating(vote)['tier']==expected
    assert h.rating(dict(vote,supported=False))['tier']=='review'
    with pytest.raises(ValueError):
        h.rating(dict(vote,depth=3))


def test_role_or_quote_failure_blocks_observation(monkeypatch):
    seed = h.generate(lambda *a:dict(seeds=[proposal()]),[row(1)])[0]
    monkeypatch.setattr(h.checks,'check_source',lambda *a:dict(direct=False))
    h.investigate(None,[row(1)],seed)
    assert not seed['tests'] and 'interest' not in seed


def test_one_source_is_preserved_when_both_hypotheses_fail(monkeypatch):
    rows = [row(i) for i in range(7)]
    seed = h.generate(lambda *a:dict(seeds=[proposal()]),rows)[0]
    hits = [dict(url=r['url'],passage=0) for r in rows[1:]]
    seed['hits'] = dict(primary=hits[:5],alternative=hits[1:],counter=hits[::-1])
    monkeypatch.setattr(h.checks,'check_source',lambda *a:dict(direct=True))
    monkeypatch.setattr(h,'rank',lambda *a:dict(tier='ordinary'))
    mock = Mock(return_value=dict(accepted=None))
    monkeypatch.setattr(h.checks,'assess',mock)
    h.investigate(None,rows,seed)
    assert mock.call_count==2 and seed['interest']['tier']=='ordinary'
    for call in mock.call_args_list:
        refs = call.args[-1]
        assert len(refs)==len({r['url'] for r in refs})==5
        assert call.kwargs['context']
    assert all(not t['accepted'] for t in seed['tests'])


def test_retrieval_must_align_with_query(monkeypatch):
    grid = {'test-SG':dict(fingerprint='same',seeds=[dict(proposal(),evidence=[])])}
    monkeypatch.setattr(h,'search',lambda *a,**kw:[dict(cell='test-JP',lead='x')])
    with pytest.raises(ValueError,match='alignment'):
        h.retrieve({},['test'],grid)


def test_keep_ordinary_accounts_rank_and_deduplicate():
    from collector.hypothesis_report import card, select
    def item(i,tier,score):
        return card('t-JP','request','Ask about sizing',[dict(row(i),channel='reddit')],
                    dict(tier=tier,total=score))
    normal = item(1,'ordinary',1)
    best = item(2,'standout',7)
    assert select([normal,item(2,'useful',3),item(3,'review',8),best])==[best,normal]


def test_control_selects_first_direct_fact_once():
    from collector.hypothesis_control import candidates
    direct = dict(row(1),direct=True)
    attempt = dict(observations=[dict(row(2),direct=False),direct])
    entry = dict(attempt,retry=dict(observations=[dict(direct,url=direct['url']+'?utm_source=x')]))
    assert list(candidates(dict(entries={'0':entry})))==[direct]


def test_narrowing_only_for_partial_same_role_and_must_reverify(monkeypatch):
    from collector.hypothesis_recovery import narrow
    rows = [row(1)]
    seed, = h.generate(lambda *a:dict(seeds=[proposal()]),rows)
    seed['validation'] = dict(verdict='partial',anchored=True,role='other')
    assert narrow(None,rows,seed) is None
    seed['validation']['role']='action'
    monkeypatch.setattr(h.checks,'check_source',lambda *a:dict(direct=False))
    result = narrow(lambda *a:dict(fact='A shorter statement'),rows,seed)
    assert not result['validation']['direct'] and result['tests']==[]
    assert seed['fact']!=result['fact']
