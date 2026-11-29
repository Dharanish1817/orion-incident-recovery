import os
import requests
import streamlit as st
st.title("ORION incident console")
base=os.getenv("ORION_URL","http://localhost:8000").rstrip("/")
def call(method,path,**kwargs):
    r=requests.request(method,base+path,timeout=90,**kwargs)
    r.raise_for_status()
    return r.json()
with st.form("incident"):
    service=st.text_input("Service","demo-worker")
    logs=st.text_area("Logs","out of memory")
    cpu=st.slider("CPU percent",0,100,95)
    errors=st.slider("Error fraction",0.0,1.0,0.2)
    submit=st.form_submit_button("Record incident")
if submit:
    try: st.success(call("POST","/incidents",json={"service":service,"logs":logs.splitlines(),"signals":{"cpu_pct":cpu,"error_rate":errors}}))
    except requests.RequestException as e: st.error(str(e))
try:
    rows=call("GET","/incidents")
    st.dataframe(rows)
    if rows:
        selected=st.selectbox("Incident ID",[r["id"] for r in rows])
        if st.button("Diagnose"): st.json(call("POST",f"/incidents/{selected}/diagnose"))
except requests.RequestException as e: st.error(str(e))
st.caption("Recovery is simulated; no production service is restarted.")
