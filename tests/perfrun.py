import json,os,time,urllib.request,urllib.parse
os.environ["no_proxy"]="*";B="http://127.0.0.1:8099";T={"kl":json.loads(urllib.request.urlopen(urllib.request.Request(B+"/api/collections/users/auth-with-password",data=json.dumps({"identity":"kl","password":"Passw0rd1234"}).encode(),headers={"Content-Type":"application/json"})).read())["token"]}
def get(p):
    t=time.time();x=json.loads(urllib.request.urlopen(urllib.request.Request(B+p,headers={"Authorization":T["kl"]}),timeout=600).read());return x,round(time.time()-t,1)
L,t=get("/api/vs/codes/list");print("list",len(L["codes"]),t,"s")
for c in [L["codes"][0]["code"],L["codes"][5]["code"],"МИ.2021"]:
    r,t=get("/api/vs/codes/report?code="+urllib.parse.quote(c));print("report",c[:30],"groups",len(r["groups"]),"oper",r["oper_rows"],t,"s", "json KB",len(json.dumps(r))//1024)
