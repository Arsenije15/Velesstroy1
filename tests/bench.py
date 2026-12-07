import json,os,urllib.request,time,sys
os.environ["no_proxy"]="*"
from playwright.sync_api import sync_playwright
B="http://127.0.0.1:8099"
def api(m,p,b=None,tok=None):
    r=urllib.request.Request(B+p,data=json.dumps(b).encode() if b is not None else None,method=m,headers={"Content-Type":"application/json",**({"Authorization":tok} if tok else {})})
    x=urllib.request.urlopen(r).read();return json.loads(x) if x else {}
if sys.argv[1]=="fill":
    SU=api("POST","/api/collections/_superusers/auth-with-password",{"identity":"root@t.local","password":"Passw0rd1234"})["token"]
    for i in range(1500):
        api("POST","/api/collections/requests/records",{"number":f"B{i}","object":"Объект "+str(i%30),"recipient":"Иванов","status":"closed" if i%3 else "open","signed_all":False},SU)
        api("POST","/api/collections/suggestions/records",{"field":"material","value":f"Материал номер {i} ГОСТ 1234-{i}","key":f"material|b{i}","count":1,"last":"2026-11-01 10:00:00.000Z"},SU)
    print("filled");sys.exit()
dur=int(sys.argv[2]) if len(sys.argv)>2 else 200
with sync_playwright() as p:
    br=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-proxy-server"])
    pg=br.new_page();st={"n":0,"b":0}
    pg.goto(B+"/");pg.fill("#li","admin");pg.fill("#lp","Passw0rd1234")
    t0=time.time();pg.click("#lb");pg.wait_for_selector("#main h1");pg.wait_for_load_state("networkidle");t1=time.time()-t0
    def onr(r):
        st["n"]+=1
        try: st["b"]+=int(r.headers.get("content-length") or 0) or len(r.body())
        except Exception: pass
    pg.on("response",onr);pg.wait_for_timeout(dur*1000)
    s2=pg.evaluate("performance.getEntriesByType('resource').concat(performance.getEntriesByType('navigation')).reduce((a,e)=>a+(e.transferSize||0),0)")
    print(json.dumps({"login_s":round(t1,2),"idle_requests":st["n"],"idle_kb":round(st["b"]/1024),"total_transfer_kb":round(s2/1024)}))
    br.close()
