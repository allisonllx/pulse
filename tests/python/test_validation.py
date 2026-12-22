from copy import deepcopy
import json

import pytest

from collector import holdout, research, validation


def test_freeze_rejects_changed_code(tmp_path):
    fingerprint = validation.verify()
    assert len(fingerprint)==64
    fake = tmp_path / 'frozen.sha256'
    fake.write_text('0'*64+'  collector/contrasts.py\n')
    with pytest.raises(ValueError,match='changed'):
        validation.verify(fake)


def test_small_sample_keeps_failures_and_leaves_the_full_sample_unchanged():
    rows = [dict(title='running club', source='reddit', basis='place mention', subject='running club',
                 url=f'https://example.org/{i}', comments=dict(status='ok',sample=i)) for i in range(10)]
    rows[0]['comments']=dict(status='empty',sample=0)
    report = dict(topic='running',markets={'SG':dict(items=rows)})
    snapshot = deepcopy(report)
    small = validation.baseline(report)
    assert [i['comments']['sample'] for i in small['markets']['SG']['items'] if 'comments' in i]==[0,1,2]
    assert report==snapshot


@pytest.mark.parametrize('topic',holdout.TOPICS)
def test_untuned_reports_have_reproducible_coverage_and_no_review(topic):
    report = json.loads((research.PUBLIC / f'{topic}.json').read_text())
    insights = json.loads((research.PUBLIC.parent / 'insights' / f'{topic}.json').read_text())
    check = insights['validation']
    assert check['fingerprint']==validation.verify()
    assert insights['latest']==report['latest']
    assert not report['leads'] and not report['comparisons']
    assert not (research.PUBLIC.parent / 'semantic' / f'{topic}.json').exists()
    assert set(report['markets'])==set(research.MARKETS)
    assert check['baseline']['links']==check['extended']['links']==insights['links']
    assert check['baseline']['comments']<=check['extended']['comments']
    assert check['retained']<=check['baseline']['leads']
    for section, limit in zip(('baseline','extended'),holdout.THREADS):
        sample=check[section]
        assert sample['threads'] <= sample['attempts'] <= limit
        assert sample['robust'] <= sample['repeated'] <= sample['leads']
    assert len(insights['findings'])==check['extended']['leads']
    for group in check['examples']:
        assert len({ref['market'] for ref in group})>=2
        for ref in group:
            item=report['markets'][ref['market']]['items'][ref['index']]
            assert item['url']==ref['url'] and item['basis']!='multiple places'


def test_channel_removal_cannot_confuse_replacement_with_replication(monkeypatch):
    findings = [dict(subject='running club',lens='test',
                     sides=[dict(fact=fact,refs=[dict(market=m),dict(market=m)])
                            for m,fact in [('SG','A'),('JP','B')]])]
    changed=deepcopy(findings)
    changed[0]['sides'][1]['fact']='another reason'
    monkeypatch.setattr(validation.contrasts,'rank_pairs',lambda *_:changed)
    report = dict(markets={})
    records = {'SG0':dict(source='web',market='SG',comments=[])}
    result=validation.snapshot(report,records,{},findings)
    assert result['lost']==[['web']] and result['robust']==0
