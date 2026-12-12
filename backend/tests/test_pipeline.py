import pytest
from backend.app.parser import parse
from backend.app.preprocess import normalize,condense
from backend.app import main,llm
from backend.app.schemas import Analysis
from fastapi.testclient import TestClient

@pytest.fixture
def client(monkeypatch):
    main.hits.clear()
    monkeypatch.setattr(main,'measure',lambda logs,s:dict(raw_tokens=100,condensed_tokens=20,reduction_pct=80,patterns_kept=len(s['patterns'])))
    monkeypatch.setattr(llm,'analyze',lambda s:Analysis(timeline=[],root_causes=[dict(rank=1,hypothesis='Unknown',confidence='Low',evidence=[])],next_steps=[]))
    return TestClient(main.app)

def test_formats():
    entries=parse('2026-12-02 10:14:03 ERROR payments-api: failed\nTraceback (most recent call last):\n  File "a.py", line 2, in run\nValueError: bad\n10.0.0.1 - - [02/Dec/2026:10:14:04 +0000] "GET / HTTP/1.1" 503 12\n2026-12-02 10:14:05 [db] ERROR: timeout\n2026/12/02 10:14:06 [warn] worker')
    assert len(entries)==4 and len(entries[0].trace)==3 and entries[1].level=='ERROR' and entries[2].service=='db'
    assert all(e.timestamp for e in entries)

def test_normalization():
    assert normalize('GET /users/42 10.0.0.1 30ms')==normalize('GET /users/99 10.0.0.2 90ms')

def test_group_order():
    s=condense(parse('2026-12-02 10:15:00 ERROR api: failed 1\n2026-12-02 10:14:00 ERROR api: failed 2\n2026-12-02 10:14:00 ERROR api: failed 3'),window='all');g=s['patterns'][0]
    assert g['count']==3 and g['first_seen'].endswith('10:14:00') and g['last_seen'].endswith('10:15:00')

@pytest.mark.parametrize('logs',['','   '])
def test_empty(client,logs): assert client.post('/analyze',json={'logs':logs}).status_code==422
@pytest.mark.parametrize('logs',['single line','garbled ^#','INFO healthy','2026-12-02 10:00:00 INFO api: ok','x'*100000])
def test_edge(client,logs): assert client.post('/analyze',json={'logs':logs}).status_code==200

def test_filters(client):
    logs='2026-12-02 09:00:00 ERROR api: bad\n2026-12-02 10:00:00 INFO other: ok'
    assert client.post('/analyze',json={'logs':logs,'service':'missing'}).status_code==422
    assert client.post('/analyze',json={'logs':logs,'service':'api','window':'15m'}).status_code==422

def test_upload(client):
    assert client.post('/analyze',files={'file':('a.log',b'INFO ok')}).status_code==200
    assert client.post('/analyze',files={'file':('a.exe',b'abc')}).status_code==415
    assert client.post('/analyze',files={'file':('a.log',b'x'*(main.LIMIT+1))}).status_code==413

@pytest.mark.parametrize('message',['LLM request timed out','LLM API request failed','LLM returned invalid structured output twice'])
def test_failure(client,monkeypatch,message):
    def fail(s): raise llm.LLMError(message)
    monkeypatch.setattr(llm,'analyze',fail)
    r=client.post('/analyze',json={'logs':'ERROR failure'});assert r.status_code==502 and r.json()['detail']==message

def test_health(client): assert client.get('/health').json()=={'status':'ok'}
