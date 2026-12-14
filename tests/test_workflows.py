import json
from types import SimpleNamespace
import pytest
from src import ai_agent
from src.dashboard import load_bundle,PAGES
from src.data_fetcher import ROOT

def test_all_dashboard_views():
    from streamlit.testing.v1 import AppTest
    app=AppTest.from_file(ROOT/'app.py',default_timeout=60).run()
    assert not app.exception
    for page in PAGES:
        app.sidebar.radio[0].set_value(page).run()
        assert not app.exception, page
    app.sidebar.radio[0].set_value('Fund Comparison').run()
    app.multiselect[0].set_value([]).run()
    assert not app.exception

def test_no_key_has_no_fake_report(tmp_path,monkeypatch):
    monkeypatch.setattr(ai_agent,'ROOT',tmp_path)
    monkeypatch.delenv('OPENAI_API_KEY',raising=False)
    state=ai_agent.generate_report(load_bundle())
    assert state['status'].startswith('INCOMPLETE')
    folder=tmp_path/state['folder']
    assert not (folder/'final_report.md').exists()
    with pytest.raises(ValueError): ai_agent.approve(folder,'Reviewer',True,state['snapshot_sha256'])

def test_real_fact_validation_and_signoff_gate(tmp_path,monkeypatch):
    # Stub only model transport; facts are actual financial results.
    import openai
    bundle=load_bundle();facts,required=ai_agent.facts_for(bundle,bundle['ranking'].index[0])
    response={'title':'Fund report','paragraphs':[' '.join('{{'+k+'}}' for k in required),'Historical evidence is uncertain; human review is required.']}
    fake=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=lambda **kwargs:SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(response)))],model='test-transport'))))
    monkeypatch.setattr(openai,'OpenAI',lambda **kwargs:fake)
    monkeypatch.setattr(ai_agent,'ROOT',tmp_path)
    monkeypatch.setenv('OPENAI_API_KEY','test-only-no-network')
    state=ai_agent.generate_report(bundle,bundle['ranking'].index[0])
    assert state['status'].startswith('VERIFIED DRAFT')
    folder=tmp_path/state['folder']
    with pytest.raises(ValueError): ai_agent.approve(folder,'',True,state['snapshot_sha256'])
    with pytest.raises(ValueError): ai_agent.approve(folder,'Test reviewer',False,state['snapshot_sha256'])
    with pytest.raises(ValueError): ai_agent.approve(folder,'Test reviewer',True,'stale-snapshot')
    assert ai_agent.approve(folder,'Test reviewer',True,state['snapshot_sha256'])['approved']
    (folder/'final_report.md').write_text('Modified report',encoding='utf-8')
    with pytest.raises(ValueError): ai_agent.approve(folder,'Test reviewer',True,state['snapshot_sha256'])
