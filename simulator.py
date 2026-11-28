import os,time,json,urllib.request
url=os.environ["API_URL"]+"/incidents"
for _ in range(20):
    try:
        req=urllib.request.Request(url,data=json.dumps({"service":"demo-worker","logs":["worker timeout"],"signals":{"error_rate":0.9}}).encode(),headers={"Content-Type":"application/json"})
        print(urllib.request.urlopen(req,timeout=5).read().decode());break
    except OSError: time.sleep(2)
else: raise RuntimeError("API unavailable")
