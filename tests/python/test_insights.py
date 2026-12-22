import json

import pytest

from collector import contrasts, insights


def synthetic():
    return {
        'TH0': dict(market='TH', index=0, subject='a new subject', source='web',
                    url='https://example.org/a', text='Can I get there without a car?', comments=[]),
        'SG0': dict(market='SG', index=0, subject='a new subject', source='reddit',
                    url='https://example.org/b', text='Several replies below',
                    comments=['Just 3 hours from downtown', 'About 2 hours from the centre']),
    }


def vectors(monkeypatch, similarity=1):
    np = pytest.importorskip('numpy')
    monkeypatch.setattr(contrasts.sem, 'embed', lambda texts: np.full((len(texts),1),similarity))


def test_votes_replies_and_ablation(monkeypatch):
    vectors(monkeypatch)
    records = synthetic()
    votes = contrasts.collect(records)
    finding, = contrasts.compare(records,votes)
    assert finding['shared']==[]
    assert [side['refs'][0]['market'] for side in finding['sides']]==['TH','SG']
    refs = finding['sides'][1]['refs']
    assert len(refs)==1 and refs[0]['replies']==2
    assert 'downtown' not in json.dumps(finding)
    records['TH0']['market'], records['SG0']['market'] = 'SG','TH'
    swapped, = contrasts.compare(records,contrasts.collect(records))
    assert [side['refs'][0]['market'] for side in swapped['sides']]==['SG','TH']
    del records['SG0']
    assert not contrasts.compare(records,contrasts.collect(records))


@pytest.mark.parametrize('change',['similarity','duplicate','unsupported','negative','same','subject'])
def test_abstain(monkeypatch,change):
    vectors(monkeypatch,0.01 if change=='similarity' else 1)
    r = synthetic()
    if change=='duplicate':
        r['SG0']['url']=r['TH0']['url']
    if change=='unsupported':
        r['TH0']['text']='Never mentioned transport'
    if change=='negative':
        r['TH0']['text']='You cannot do this trip without a car'
    if change=='same':
        r['TH0']['market']='SG'
    if change=='subject':
        r['TH0']['subject']='unrelated'
    assert not contrasts.compare(r,contrasts.collect(r))


def test_counterexamples_and_local_writer_failure(monkeypatch,tmp_path):
    vectors(monkeypatch)
    records = synthetic()
    records['SG1']=dict(records['TH0'],market='SG',index=1,url='https://example.org/c')
    monkeypatch.setattr(insights.sem,'PRIVATE',tmp_path)
    monkeypatch.setattr(insights.sem,'observations',lambda *_:records)
    def missing(*args):
        raise insights.httpx.ConnectError('Ollama unavailable')
    monkeypatch.setattr(insights,'brainstorm',missing)
    report = insights.build(dict(topic='test',latest='now'),'batch')
    finding, = report['findings']
    assert finding['counter'][0]['market']=='SG'
    assert 'experiment' not in finding
    assert 'anchor' not in json.dumps(report)


def test_model_verdict_alone_cannot_pass():
    pool = {'SG0':dict(text='A place with 20 beds',comment=0),
            'TH0':dict(text='Offers private rooms',comment=0)}
    d = dict(a=dict(id='SG0',fact='A place with 100 beds'),
             b=dict(id='TH0',fact='Private rooms are advertised'),question='Which room works?')
    v = dict(a=dict(span='20 beds',verdict='supported'),b=dict(span='private rooms',verdict='supported'),
             comparison='specific')
    assert insights.check(d,v,synthetic(),pool)=='unverified number'
    d['a']['fact']='A place with 20 beds'
    v['b']['span']='20 beds'
    assert insights.check(d,v,synthetic(),pool)=='missing exact passage'
    assert not insights.pairs_from([d|{'b':dict(id='XX0')}],pool,synthetic(),'a new subject')
    assert not insights.acceptable_question('Would @someone order?')


@pytest.mark.parametrize('unavailable', [False,True])
def test_refresh_automatically_analyses_and_preserves_base_report(tmp_path, monkeypatch, unavailable):
    from http.server import ThreadingHTTPServer
    from types import SimpleNamespace
    from threading import Lock, Thread
    from collector import scan_server, research

    batch = '2026-12-22'
    report = dict(topic='matcha',latest='now',unavailable=0,markets={'SG':{'items':[{}]}})
    monkeypatch.setattr(research, 'today', lambda: batch)
    monkeypatch.setattr(research, 'Monid', lambda *_:SimpleNamespace(client=SimpleNamespace(close=lambda:None)))
    monkeypatch.setattr(research, 'research', lambda *_args, **_kw: report)
    def analyse(result, date, directory):
        assert result==report and date==batch
        if unavailable:
            raise ImportError('No embedding model')
        insights.save(directory/'matcha.json',dict(topic='matcha',findings=[]))
    monkeypatch.setattr(insights,'publish',analyse)
    gate = Lock()
    manager = SimpleNamespace(publication=tmp_path/'scans')
    executor = SimpleNamespace(submit=lambda fn:fn())
    with ThreadingHTTPServer(('127.0.0.1',0),None) as server:
        server.RequestHandlerClass = scan_server.make_handler(manager,executor,gate,port=server.server_port)
        worker = Thread(target=server.serve_forever,daemon=True)
        worker.start()
        try:
            with insights.httpx.Client(base_url=f'http://127.0.0.1:{server.server_port}', trust_env=False) as client:
                response = client.post('/api/research',json={'topic':'matcha'})
                assert response.status_code==202 and not gate.locked()
                assert client.get('/data/research/matcha.json').json()==report
                assert response.json()['analysis']==('unavailable' if unavailable else 'complete')
                if not unavailable:
                    assert client.get('/data/insights/matcha.json').json()['findings']==[]
        finally:
            server.shutdown()
            worker.join()
