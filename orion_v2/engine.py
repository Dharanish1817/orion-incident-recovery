"""Deterministic specialist agents. Evidence is data, never executable instructions."""
import math,re,time
from typing import TypedDict
from collections import Counter

RULES={
    "memory_pressure":("memory_pct",90,("out of memory","oom killed","allocation failed")),
    "cpu_saturation":("cpu_pct",90,("cpu throttled","run queue saturated")),
    "dependency_timeout":("dependency_latency_ms",1000,("upstream timeout","dependency unavailable")),
    "queue_backlog":("queue_depth",500,("queue backlog","consumer lag")),
}
HISTORY=[
    {"id":"runbook-memory","cause":"memory_pressure","text":"Memory exhaustion allocation failed oom killed; verify memory pressure and application errors."},
    {"id":"runbook-cpu","cause":"cpu_saturation","text":"CPU throttled run queue saturated; verify utilization and request errors."},
    {"id":"runbook-dependency","cause":"dependency_timeout","text":"Upstream timeout dependency unavailable; check upstream latency; do not restart blindly."},
    {"id":"runbook-queue","cause":"queue_backlog","text":"Queue backlog consumer lag; verify depth and errors."},
]
def terms(s): return set(re.findall(r"\w+",s.lower()))
def retrieve(logs,history=HISTORY,k=2):
    q=terms(" ".join(logs))
    ranked=sorted(history,key=lambda r:len(q & terms(r["text"]))/max(1,len(q|terms(r["text"]))),reverse=True)
    return [r for r in ranked if q & terms(r["text"])][:k]
def collect(s):
    metrics=s["incident"]["metrics"]; logs=s["incident"]["logs"]
    if not all(isinstance(v,(float,int)) and math.isfinite(v) and v>=0 for v in metrics.values()): raise ValueError("Invalid metrics")
    if metrics.get("error_rate",0)>1 or any(metrics.get(k,0)>100 for k in ("cpu_pct","memory_pct")): raise ValueError("Invalid metric units")
    return {"metric_evidence":[{"id":"metric:"+k,"metric":k,"value":v} for k,v in metrics.items()], "log_evidence":[{"id":"log:"+str(i),"text":line} for i,line in enumerate(logs)]}
def metric_agent(s):
    m=s["incident"]["metrics"]; return {"metric_votes":[{"cause":cause,"evidence":"metric:"+key} for cause,(key,threshold,_) in RULES.items() if m.get(key,0)>=threshold]}
def log_agent(s):
    return {"log_votes":[{"cause":cause,"evidence":r["id"]} for cause,(_,_,phrases) in RULES.items() for r in s["log_evidence"] if any(p in r["text"].lower() for p in phrases)]}
def history_agent(s): return {"historical_evidence":retrieve(s["incident"]["logs"],s.get("history",HISTORY))}
def synthesis(s):
    a={r["cause"]:r["evidence"] for r in s["metric_votes"]}; b={}
    for r in s["log_votes"]: b.setdefault(r["cause"],[]).append(r["evidence"])
    agreed=sorted(set(a)&set(b)); cause=agreed[0] if len(agreed)==1 else "unknown" if len(agreed)>1 or a or b else "healthy"
    evidence=[a[cause],*b[cause]] if cause in agreed else []
    return {"candidate":{"cause":cause,"evidence":evidence,"ambiguous":len(agreed)>1}}
def verify(s):
    c=s["candidate"]; i=s["incident"]; known={e["id"] for e in s["metric_evidence"]+s["log_evidence"]}
    verified=c["cause"] in RULES and len(c["evidence"])>=2 and set(c["evidence"])<=known and i["metrics"].get("error_rate",0)>=.1
    cause=c["cause"] if verified or c["cause"]=="healthy" else "unknown"
    # Only the fictional demo-worker is eligible, never a real target.
    action="simulate_restart" if verified and cause in {"memory_pressure","cpu_saturation"} and i["service"]=="demo-worker" else "none"
    return {"decision":{"cause":cause,"verified":verified,"evidence":c["evidence"] if verified else [],"proposed_action":action,"requires_approval":action!="none","historical_evidence":s["historical_evidence"]}}
NODES=[("collect",collect),("metrics",metric_agent),("logs",log_agent),("history",history_agent),("synthesis",synthesis),("verify",verify)]
def diagnose(incident,history=None,use_graph=False):
    start=time.perf_counter(); state={"incident":incident}
    if history is not None: state["history"]=history
    if use_graph:
        from langgraph.graph import StateGraph,START,END
        class State(TypedDict,total=False):
            incident:dict; history:list; metric_evidence:list; log_evidence:list; metric_votes:list; log_votes:list; historical_evidence:list; candidate:dict; decision:dict
        g=StateGraph(State)
        for name,fn in NODES:g.add_node(name,fn)
        for a,b in zip([START]+[n for n,_ in NODES],[n for n,_ in NODES]+[END]):g.add_edge(a,b)
        state=g.compile().invoke(state)
    else:
        for _,fn in NODES:state.update(fn(state))
    return {**state["decision"],"latency_ms":(time.perf_counter()-start)*1000,"agents":[n for n,_ in NODES]}
