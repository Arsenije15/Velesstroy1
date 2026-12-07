import re
t=open("/home/claude/pbtest/chain.out").read();ok=tot=0;bad=[];n=0
for l in t.splitlines():
    m=re.search(r"(\d+)/(\d+) passed",l) or re.search(r"прошло (\d+) из (\d+)",l)
    if m:
        n+=1;a,b=int(m.group(1)),int(m.group(2));ok+=a;tot+=b
        if a!=b: bad.append(l)
    elif l.strip() and l.strip()!="DONE": bad.append("NORESULT "+l)
print(n,ok,tot,bad, "DONE" in t)
