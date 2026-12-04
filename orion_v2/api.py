import os,hmac
from fastapi import FastAPI,HTTPException,Header
from pydantic import BaseModel,Field
from prometheus_client import Counter,Histogram,generate_latest,CONTENT_TYPE_LATEST
from fastapi.responses import Response
from .engine import diagnose,HISTORY
from .store import Ledger
app=FastAPI(title="ORION v2 — controlled research simulation")
count=Counter("orion_v2_diagnoses_total","Diagnoses",["cause"])
latency=Histogram("orion_v2_diagnosis_seconds","Diagnosis duration")
actions=Counter("orion_v2_simulations_total","Simulated recovery records")
def ledger():return Ledger(os.environ.get("ORION_LEDGER","orion-v2.sqlite"))
class Incident(BaseModel):
    service:str=Field(min_length=1,max_length=80)
    logs:list[str]=Field(min_length=1,max_length=100)
    metrics:dict[str,float]
class Approval(BaseModel):
    approved:bool
    actor:str=Field(min_length=1,max_length=80)
def authorize(token):
    secret=os.getenv("ORION_APPROVAL_TOKEN")
    if not secret or not token or not hmac.compare_digest(token,secret):raise HTTPException(403,"Approval credential required")
def handle(fn):
    try:return fn()
    except KeyError:raise HTTPException(404,"Incident not found")
    except ValueError as e:raise HTTPException(409,str(e))
@app.get("/health")
def health():return {"ok":True,"simulation_only":True}
@app.post("/incidents")
def ingest(body:Incident):
    if any(len(x)>2000 for x in body.logs) or len(body.metrics)>50:raise HTTPException(400,"Input too large")
    return {"id":ledger().add(body.model_dump())}
@app.get("/incidents/{i}")
def get(i:int):return handle(lambda:{**ledger().read(i),"audit":ledger().events(i)})
@app.post("/incidents/{i}/diagnose")
def run(i:int):
    def op():
        db=ledger(); r=db.read(i)
        with latency.time():d=diagnose(r["incident"],HISTORY+db.history(),os.getenv("ORION_LANGGRAPH")=="1")
        db.propose(i,d); count.labels(d["cause"]).inc();return d
    return handle(op)
@app.post("/incidents/{i}/approve")
def approve(i:int,body:Approval,x_approval_token:str|None=Header(default=None)):
    authorize(x_approval_token);return handle(lambda:(ledger().approve(i,body.actor,body.approved) or {"status":"approved" if body.approved else "rejected"}))
@app.post("/incidents/{i}/simulate")
def simulate(i:int,body:Approval,x_approval_token:str|None=Header(default=None)):
    authorize(x_approval_token)
    if not body.approved:raise HTTPException(400,"Explicit simulation confirmation required")
    def op():
        status=ledger().simulate(i,body.actor)
        if status=="simulated_restart_recorded":actions.inc()
        return {"status":status,"real_service_changed":False}
    return handle(op)
@app.get("/metrics")
def metrics():return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
