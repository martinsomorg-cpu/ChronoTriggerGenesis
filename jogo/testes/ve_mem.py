import json,base64,sys,re
s=open('ferramentas/regras.py',encoding='utf8').read(); g={}
i=s.index('REGIOES ='); exec(s[i:s.index('TABELAS',i)],g)
j=json.load(open(sys.argv[1])); w=base64.b64decode(j[sys.argv[2]])
for a,b in g['REGIOES'][1:]+g['SOLTAS']:
    if a in(0x5E08,): 
        for k in range(11): 
            r=w[0x5E00+0x80*k:0x5E80+0x80*k]
            if any(r[0x28:]): print('bat',k,' '.join('%X:%X'%(q,v) for q,v in enumerate(r) if v))
        continue
    l=['%X:%X'%(x,w[x]) for x in range(a,b) if w[x]]
    if l: print('%X-%X'%(a,b),' '.join(l)[:700])
