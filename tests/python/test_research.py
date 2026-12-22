import json
import httpx
import pytest

from collector.monid import Monid, WEB
from collector.research import MARKETS, TOPICS, publish, research
from collector.research_queries import queries, Query
from collector.research_evidence import comment_counts, evidence, source_url


def test_control_and_local_search_are_separate():
    jobs = list(queries('travel'))
    assert len(jobs) == 60
    for code in MARKETS:
        controls = [j for j in jobs if j.market == code and j.source == 'control']
        assert [j.term for j in controls] == ['capsule hotel', 'glamping']
        assert all(j.web()['location'] == code for j in controls)
    assert any(j.term == 'グランピング 東京' and j.language == 'ja' for j in jobs)


@pytest.mark.parametrize('price,tag', [(0.01, True), (None, True), (0, False)])
def test_never_run_unverified_prices(tmp_path, monkeypatch, price, tag):
    monkeypatch.setenv('MONID_API_KEY', 'test')
    def handler(req):
        assert req.url.path == '/v1/inspect'
        return httpx.Response(200, json={**json.loads(req.content), 'tags': ['free'] if tag else [],
            'price': {'type': 'PER_CALL', 'amount': {'value': price, 'currency': 'USD'}}})
    api = Monid(tmp_path, transport=httpx.MockTransport(handler))
    with pytest.raises(ValueError):
        api.fetch(WEB, {'query':'tea'})
    with pytest.raises(ValueError):
        api.fetch('/search', {})
    assert not api.calls


def test_quota_stops_provider_and_cache_is_reusable(tmp_path, monkeypatch):
    monkeypatch.setenv('MONID_API_KEY', 'test')
    price = dict(type='PER_CALL', amount={'currency':'USD','value':0})
    def handler(req):
        body = json.loads(req.content)
        if req.url.path == '/v1/inspect':
            return httpx.Response(200,json={**body, 'tags':['free'], 'price':price})
        if body['input']['body']['query'] == 'quota':
            return httpx.Response(429)
        return httpx.Response(200,json={**body,'price':price,'cost':price['amount'],
            'status':'COMPLETED','completedAt':'2026-12-10T10:00:00Z',
            'providerResponse':{'httpStatus':200}, 'output':{'posts':[{'title':'Tea'}]}})
    api = Monid(tmp_path, transport=httpx.MockTransport(handler))
    endpoint = '/free/reddit/search'
    assert api.fetch(endpoint, {'query':'matcha'})['status']=='ok'
    assert api.fetch(endpoint, {'query':'quota'})['status']=='quota'
    assert api.fetch(endpoint, {'query':'different'})['status']=='quota'
    assert api.calls == 2
    offline = Monid(tmp_path, offline=True)
    assert offline.fetch(endpoint, {'query':'matcha'})['rows'][0]['title']=='Tea'
    assert offline.fetch(endpoint, {'query':'new'})['status']=='uncached'


def test_evidence_requires_place_topic_and_valid_source():
    q = Query('JP','matcha cafe','web','抹茶カフェ 東京','ja')
    row = {'title':'抹茶パフェ', 'url':'https://example.com/tea'}
    assert evidence('matcha',q,row) is None
    assert evidence('matcha',q,{**row,'title':'東京の珈琲'}) is None
    hit = evidence('matcha',q,{**row,'snippet':'東京'})
    assert hit['location']=='東京'
    assert hit['themes']['Fruit or dessert combinations']=='パフェ'
    assert evidence('matcha',q,{**row,'snippet':'東京 Seoul'})['basis']=='multiple places'
    assert source_url('javascript:alert(0)') is None
    assert source_url('https://instagram.com/profile/') is None
    assert source_url('https://youtu.be/123456789ab?t=12') == source_url('https://www.youtube.com/watch?v=123456789ab')


def test_thread_signals_are_nonexclusive_and_deduplicated():
    assert comment_counts([{'text':'Harga?'},{'text':' harga? '},{'text':'next episode'}]) == {
        'sample':2,'signals':{'Questions':1,'Cost or payment':1,'Requests for more episodes':1}}


def test_shared_pages_do_not_count_as_distinctive_and_empty_never_overwrites(tmp_path):
    class Fake:
        def fetch(self, path, params):
            return {'status':'ok','rows':[{'title':'Tokyo Singapore matcha latte', 'url':'https://a.example/'},
                                        {'title':'Matcha Uji', 'snippet': '東京' if params['location']=='JP' else 'Singapore',
                                         'url':'https://b.example/'}]}
    report = research(Fake(), 'matcha', ['SG','JP'], comments=0)
    assert report['comparisons']==[]
    assert report['controls'][0]['common']==2
    publish(report,tmp_path)
    report['unavailable']=1
    with pytest.raises(ValueError):
        publish(report,tmp_path)
    assert json.loads((tmp_path/'matcha.json').read_text())['unavailable']==0


@pytest.mark.parametrize('topic', TOPICS)
def test_published_pilot_has_traceable_citations(topic):
    from collector.research import PUBLIC
    report = json.loads((PUBLIC / f'{topic}.json').read_text())
    assert report['topic']==topic
    assert report['markets'] and not report['unavailable']
    assert 'monid_live_' not in json.dumps(report)
    for comparison in report['comparisons']:
        for code, refs in comparison['references'].items():
            g = report['markets'][code]
            for index in refs:
                item = g['items'][index]
                assert item['basis']!='multiple places' and source_url(item['url'])
                assert comparison['theme'] in item['themes']
                assert g['searches'][item['search']]['subject']==comparison['subject']
