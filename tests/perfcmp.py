import json,os,sys,time,urllib.request,urllib.parse
os.environ["no_proxy"]="*";B="http://127.0.0.1:8099"
tok=json.loads(urllib.request.urlopen(urllib.request.Request(B+"/api/collections/users/auth-with-password",data=json.dumps({"identity":"kl","password":"Passw0rd1234"}).encode(),headers={"Content-Type":"application/json"})).read())["token"]
def get(p):
    t=time.time();x=json.loads(urllib.request.urlopen(urllib.request.Request(B+p,headers={"Authorization":tok}),timeout=900).read());return x,round(time.time()-t,1)
out={};L,t=get("/api/vs/codes/list");print("list",t);L2,t2=get("/api/vs/codes/list");print("list again",t2);out["list"]=L
for c in ["ВС.24.П0-Э1.3-РД-AC-02-КЖ2.3.2","ВС.24.П0-Э1.3-РД-АС-00-КЖ2","МИ.2021"]:
    r,t=get("/api/vs/codes/report?code="+urllib.parse.quote(c));print("report",c,t,"s groups",len(r["groups"]));out[c]=r
json.dump(out,open(sys.argv[1],"w"),ensure_ascii=False,sort_keys=True)
