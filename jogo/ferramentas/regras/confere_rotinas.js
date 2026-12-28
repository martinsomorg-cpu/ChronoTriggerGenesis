// Juiz das rotinas que o motor chama direto (as RAIZES de regras.py: servicos, menu, alvos, listas de tecnicas): cada vez que o jogo original entra numa delas,
// a mesma memoria vai para o codigo original e para o traduzido, e o que cada um deixou e comparado. Com LIM=out/regras/limites.json avisa de acesso fora dos pedacos guardados.
// uso: node confere_rotinas.js <traduzido.gen.js> <estado> <quadros> <nome=ENDERECO,...> [semente]   (DIR=1/2: direcao apertada ate a luta comecar)
const fs=require("fs"),pt=require("path"); const src=fs.readFileSync(pt.join(__dirname,"confere_luta.js"),"utf8"); const [,,gen,pre,NQ,LISTA,SEM]=process.argv;
process.argv=[process.argv[0],process.argv[1],gen,pre,"0","f_C18120_10",SEM||"1"]; const corta=src.indexOf("const FECHA=");
let ini=src.slice(0,corta).replace('require("./cpu.js")','require("'+pt.join(__dirname,"cpu.js").replaceAll("\\","/")+'")').replace(/const a=new Cpu\(pre\);[^\n]*\n[^\n]*/,'const a=new Cpu(pre);').replace(/^const fs=require\("fs"\),/m,'const ');
ini=ini.replace("const [,,gen,pre,NS,raiz,SEM]=process.argv;","const raiz='f_C18120_10',NS=0;");
// com o banco 0 a vista so vale a memoria baixa: acima de 2000 o traduzido leria a RAM no lugar da ROM
ini=ini.replace("U=process.env.USO?a=>{USW[a]=1;return a}:a=>a","U=a=>{if((DBV&0x7F)<0x40&&a>=0x2000&&a<0x10000)throw new Error('banco 0 em '+a.toString(16));return a}").replace(/DBX=b=>\{[^}]*\}/,"DBX=b=>{DBV=b}");
ini=ini.replace("console.log('F","console.log(NOMEA+' F").replace("const USW=","let NOMEA='';const USW=");
const RA=Object.fromEntries(LISTA.split(",").map(x=>x.split("=")).map(([n,e])=>[parseInt(e,16),n]));
eval(ini+`
const CORT=${JSON.stringify(["servico","mensagem","aviso","le_controle","som","itens_nada","itens_devolve","item_devolve","item_ganha","fim_luta"])}; const usou={};
const F=eval("(()=>{const "+CORT.map(n=>n+"=()=>{usou['"+n+"']=1;throw new Error('corte "+n+"')}").join(",")+";\\n"+FT+"\\nreturn {"+Object.keys(RA).map(e=>RA[e]+":f_"+(+e).toString(16).toUpperCase()+"_10").join(",")+"}})()");
const C={},D={},V={};
function prova(m0,nome,muda){
  const o=copia(m0),t=copia(m0); if(muda){muda(o);muda(t)} o.intr=()=>{}; const s0=o.S; const rtl=ROT_RTL[nome]; const alvo=s0+(rtl?3:2); let k=0; while(o.S<alvo){o.passo(); if(++k>3e6){C[nome+' nao volta']=1;return}}
  w=t.w; io=t.io; S=t.S; A=t.A; AL=A&255; AH=A>>8; X=t.X; Y=t.Y; gC=t.C; gZ=t.Z?0:1; gN=t.N; gV=t.V; DBV=DB0; GI=0;
  NOMEA=nome; try{F[nome]()}catch(e){V[nome+': '+e.message]=(V[nome+': '+e.message]||0)+1;return}
  C[nome]=(C[nome]||0)+1; const d=[]; for(let i=0;i<0x20000;i++)if(o.w[i]!=w[i]&&!(i>=0x500&&i<0x800))d.push(i);
  if(d.length){D[nome]=(D[nome]||0)+1; if(D[nome]<4)console.log('DIF',nome,d.length,d.slice(0,10).map(i=>i.toString(16)+':'+o.w[i].toString(16)+'/'+w[i].toString(16)).join(' '))}
}
const ROT_RTL={}; for(const e in RA){let p=e&0x3FFFFF,k=0; ROT_RTL[RA[e]]=+(process.env.RTL||'').split(',').includes(RA[e])}
const FORCA={regras_alvos:m=>{for(let k=0;k<0x43;k++){const v=k<0x22?k:0x80|k-0x22; prova(m,'regras_alvos',c=>{c.w[0x960D]=v})}}};
for(const n of ['regras_tec1','regras_tec2','regras_tec3'])FORCA[n]=m=>{for(let k=0;k<3;k++)prova(m,n,c=>{c.w[6]=k;for(let h=0;h<7;h++){c.w[0x2830+h]=8;c.w[0x2837+h]=0xFF}})};
const dir=process.env.DIR?parseInt(process.env.DIR,16):0; let q1=-1; a.fim=c=>{ if(q1<0){c.io[0x4219]=dir;c.io[0x4218]=0} else poe_bt(c,q1) };
const vez={}; for(let n=0;n<6e8;n++){const p=a.PB<<16|a.PC; if(p==0xC18120&&q1<0)q1=a.quadro; const nm=RA[p]; if(nm&&a.M==1){vez[nm]=(vez[nm]||0)+1; if(vez[nm]<=40||vez[nm]%25==0){if(FORCA[nm]&&vez[nm]<=6)FORCA[nm](a); prova(a,nm)}} a.passo(); if(q1>=0&&a.quadro-q1>+NQ)break; if(q1<0&&a.quadro>3000)break}
console.log(pre.split('/').pop(),'quadros',a.quadro-q1,'provadas',JSON.stringify(C),'com diferenca',JSON.stringify(D),'cortes',JSON.stringify(V));
`);
