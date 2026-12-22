import pytest

from collector import retrieval_holdout as trial


def test_trial_input_registry_does_not_change_the_site(tmp_path, monkeypatch):
    monkeypatch.setattr(trial,'WORK',tmp_path)
    config = trial.frozen_config()
    before = (trial.rf.PUBLIC,trial.rf.ROOT)
    registry = (trial.research.TOPICS,trial.research.THEMES,trial.research.SUBJECTS)
    saved = tuple(dict(d) for d in registry)
    with pytest.raises(RuntimeError, match='example'):
        with trial.inputs(config):
            assert trial.rf.PUBLIC == tmp_path/'reports'
            for topic in config['topics']:
                assert len(list(trial.research.queries(topic,config['markets'])))==30
                assert not trial.research.THEMES[topic]
            raise RuntimeError('example')
    assert saved==registry
    assert before==(trial.rf.PUBLIC,trial.rf.ROOT)


def test_changed_inputs_rejected_before_model_call(tmp_path,monkeypatch):
    monkeypatch.setattr(trial,'WORK',tmp_path)
    config = trial.frozen_config()
    report = dict(markets=dict.fromkeys(config['markets']),unavailable=0)
    rows = {'a':dict(text='one')}
    monkeypatch.setattr(trial.rf,'corpus',lambda *_:(report,rows))
    trial.snapshot(config)
    rows['a']['text']='two'
    with pytest.raises(ValueError,match='Evidence'):
        trial.snapshot(config)


def test_nested_attempts_must_use_the_exact_reply():
    rows = dict(A=dict(market='A',url='a',text='post',comments=['reply']))
    entry = dict(input=trial.rf.sem.digest(rows),pool={'A.1':dict(id='A',reply=1,text='reply')},
                 selection=None,rejection='no pair')
    final = dict(entry,first=entry)
    assert trial.summarize(final,rows)['first']['poolIds']==['A.1']
    entry['pool']={'A.1':dict(id='A',reply=1,text='post')}
    with pytest.raises(ValueError,match='Passage'):
        trial.summarize(final,rows)
