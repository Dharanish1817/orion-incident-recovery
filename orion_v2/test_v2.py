import pytest
from fastapi.testclient import TestClient
from .engine import diagnose
from .store import Ledger
from .api import app
from .benchmark import scenarios
INC={"service":"demo-worker","logs":["oom killed"],"metrics":{"memory_pct":95,"error_rate":.3}}
def test_evidence():
    d=diagnose(INC);assert d["cause"]=="memory_pressure" and d["verified"];assert set(d["evidence"])=={"metric:memory_pct","log:0"}
def test_non_demo_blocked():assert diagnose({**INC,"service":"external"})["proposed_action"]=="none"
def test_ambiguous():assert diagnose({**INC,"logs":["oom killed","cpu throttled"],"metrics":{"memory_pct":95,"cpu_pct":95,"error_rate":.2}})["cause"]=="unknown"
def test_invalid_metric():
    with pytest.raises(ValueError):diagnose({**INC,"metrics":{"cpu_pct":float("nan")}})
def test_log_only_not_verified():assert not diagnose({**INC,"metrics":{"error_rate":.3}})["verified"]
def test_ledger(tmp_path):
    db=Ledger(tmp_path/"x.sqlite");i=db.add(INC);db.propose(i,diagnose(INC))
    with pytest.raises(ValueError):db.simulate(i,"operator")
    db.approve(i,"reviewer",True);assert db.simulate(i,"operator")=="simulated_restart_recorded";assert db.simulate(i,"operator")=="already_simulated"
    assert [e["event"] for e in db.events(i)]==["ingested","diagnosed","approved","simulated_restart_recorded"]
def test_reject(tmp_path):
    db=Ledger(tmp_path/"x.sqlite");i=db.add(INC);db.propose(i,diagnose(INC));db.approve(i,"reviewer",False)
    with pytest.raises(ValueError):db.simulate(i,"operator")
def test_api(tmp_path,monkeypatch):
    monkeypatch.setenv("ORION_LEDGER",str(tmp_path/"api.sqlite"));monkeypatch.setenv("ORION_APPROVAL_TOKEN","test-only")
    c=TestClient(app);i=c.post("/incidents",json=INC).json()["id"];assert c.post(f"/incidents/{i}/diagnose").status_code==200
    body={"approved":True,"actor":"reviewer"};h={"X-Approval-Token":"test-only"}
    assert c.post(f"/incidents/{i}/simulate",json=body,headers=h).status_code==409
    assert c.post(f"/incidents/{i}/approve",json=body).status_code==403
    assert c.post(f"/incidents/{i}/approve",json=body,headers=h).status_code==200
    assert c.post(f"/incidents/{i}/simulate",json=body,headers=h).json()["real_service_changed"] is False
    assert "orion_v2_diagnoses_total" in c.get("/metrics").text
def test_synthetic_cases():
    rows=scenarios();assert len(rows)==64
    assert all(diagnose(r["incident"])["cause"]==r["expected"] for r in rows)
def test_graph():
    pytest.importorskip("langgraph")
    assert diagnose(INC,use_graph=True)["cause"]==diagnose(INC)["cause"]
