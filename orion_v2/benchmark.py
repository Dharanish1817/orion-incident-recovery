"""Seeded synthetic evaluation: clean, noisy, ambiguous and healthy scenarios."""
import argparse,json,random,statistics
from pathlib import Path
from .engine import diagnose,RULES
def scenarios(seed=42):
    rng=random.Random(seed); rows=[]
    for cause,(key,threshold,phrases) in RULES.items():
        for i in range(10):
            value=threshold+rng.uniform(.01,9)
            if key.endswith("_pct"):value=min(value,100)
            rows.append({"expected":cause,"incident":{"service":"demo-worker","logs":["routine event",phrases[i%len(phrases)]],"metrics":{key:value,"error_rate":rng.uniform(.11,.6)}}})
        # Partial evidence is deliberately labeled unknown.
        for i in range(3):
            rows.append({"expected":"unknown","incident":{"service":"demo-worker","logs":["routine event"],"metrics":{key:threshold,"error_rate":.2}}})
    for i in range(10):
        rows.append({"expected":"healthy","incident":{"service":"demo-worker","logs":["routine event"],"metrics":{"cpu_pct":rng.uniform(10,80),"memory_pct":rng.uniform(10,80),"error_rate":.01}}})
    rows.extend([{"expected":"unknown","incident":{"service":"demo-worker","logs":["oom killed","cpu throttled"],"metrics":{"memory_pct":95,"cpu_pct":95,"error_rate":.2}}},{"expected":"unknown","incident":{"service":"demo-worker","logs":["oom killed"],"metrics":{"memory_pct":95,"error_rate":.01}}}])
    rng.shuffle(rows);return rows
def main():
    p=argparse.ArgumentParser();p.add_argument("--graph",action="store_true");p.add_argument("--output",default="results/orion-v2.json");a=p.parse_args()
    rows=[]
    for r in scenarios():rows.append({**r,"result":diagnose(r["incident"],use_graph=a.graph)})
    negatives=[r for r in rows if r["expected"] in {"healthy","unknown"}]
    report={"seed":42,"graph":a.graph,"scenarios":len(rows),"accuracy":sum(r["expected"]==r["result"]["cause"] for r in rows)/len(rows),"false_positive_rate":sum(r["result"]["verified"] for r in negatives)/len(negatives),"median_latency_ms":statistics.median(r["result"]["latency_ms"] for r in rows),"rows":rows,"limitations":"Synthetic rules aligned with scenario definitions; no claim of real incident accuracy."}
    out=Path(a.output);out.parent.mkdir(exist_ok=True,parents=True);out.write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!="rows"},indent=2))
if __name__=="__main__":main()
