import re
L=open('/home/claude/pbtest/chain.out',encoding='utf-8').read().splitlines()
bad=[]
for l in L:
    if l=='DONE': continue
    m=re.search(r'(\d+)\s*/\s*(\d+)\s*passed',l) or re.search(r'прошло (\d+) из (\d+)',l)
    if not m or m.group(1)!=m.group(2): bad.append(l)
print(len(L),'lines; bad:',bad, 'DONE' in L)
