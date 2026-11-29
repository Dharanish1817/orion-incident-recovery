"""Deterministic incident triage independent of the AI provider."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class Triage:
    severity: str
    reasons: tuple[str, ...]
    recovery_allowed: bool

def classify(service, signals, logs):
    reasons=[]
    for key, threshold in {"error_rate":0.1,"cpu_pct":90,"memory_pct":90}.items():
        value=signals.get(key,0)
        if not math.isfinite(value):
            raise ValueError("Nonfinite metric")
        if value>=threshold:
            reasons.append(key)
    if any("out of memory" in line.lower() for line in logs):
        reasons.append("oom")
    severity="critical" if len(reasons)>=2 else "warning" if reasons else "normal"
    return Triage(severity,tuple(reasons),service=="demo-worker" and severity=="critical")
