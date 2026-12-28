// Juiz das regras de luta: o laco inteiro da batalha traduzido (traduz_regras.py) contra o codigo original, com os mesmos botoes.
// Os dois rodam no simulador (cpu.js); no traduzido, so os servicos (desenho, menu, espera de quadro) usam o codigo original. A memoria e comparada em cada servico.
// uso: node confere_luta.js <traduzido.gen.js> <estado> <servicos> <funcao, ex. f_C18120_10> [semente dos botoes]
const fs=require("fs"),{Cpu,ROM}=require("./cpu.js"); const [,,gen,pre,NS,raiz,SEM]=process.argv;
// LIM=arquivo: os pedacos da memoria que o jogo guarda (regras.py); avisa de um acesso com indice que comeca num pedaco e cai fora dele
const LIMR=process.env.LIM?JSON.parse(fs.readFileSync(process.env.LIM)):null,LIMV={}; const LIMF=LIMR&&((a,f)=>{if(a>0xFFFF)return;const r=LIMR.find(([i,z])=>a>=i-8&&a<z);if(r&&f<r[1]&&f>=r[0])return;const k=a.toString(16);if(!LIMV[k]){LIMV[k]=1;console.log('FORA',k,'cai em',f.toString(16))}});
const USW=new Uint8Array(0x20000),USR=new Uint8Array(0x400000); const U=process.env.USO?a=>{USW[a]=1;return a}:a=>a, UR=process.env.USO?a=>{USR[a]=1;return a}:a=>a;
const DB0=parseInt(process.env.DBK||'7E',16);let DBV=DB0,w,S,A=0,AL=0,AH=0,X=0,Y=0,gZ=0,gN=0,gC=0,gV=0,io=new Uint8Array(0x6000),fora=0,impar=0,pares=0;
const m=a=>a&0x1FFFF, RB=a=>w[U(a)],RW=a=>w[U(a)]|w[U(a+1)]<<8,IX=(a,i)=>(LIMF&&LIMF(a,a+i&0xFFFF),a&0x10000|a+i&0xFFFF),RBX=(a,i)=>w[U(IX(a,i))],RWX=(a,i)=>w[U(IX(a,i))]|w[U(IX(a,i+1))]<<8,WB=(a,v)=>{w[U(a)]=v},WW=(a,v)=>{w[U(a)]=v;w[U(a+1)]=v>>8},WBX=(a,i,v)=>{w[U(IX(a,i))]=v},WWX=(a,i,v)=>{w[U(IX(a,i))]=v;w[U(IX(a,i+1))]=v>>8};
const RBD=RB,RWD=RW,WBD=WB,WWD=WW,PL=a=>RW(a)|w[U(a+2)]<<16,G=a=>(a>>16&0xFE)==0x7E?w[U(a&0x1FFFF)]:ROM[UR(a&0x3FFFFF)],RBDL=G,RWDL=a=>G(a)|G(a+1)<<8,WBDL=(a,v)=>{w[U(a&0x1FFFF)]=v},WWDL=(a,v)=>{w[U(a&0x1FFFF)]=v;w[U(a+1&0x1FFFF)]=v>>8};
const LB=a=>ROM[UR(a&0x3FFFFF)],LW=a=>LB(a)|LB(a+1)<<8,LBX=(a,i)=>LB(a+i),LWX=(a,i)=>LW(a+i);
const IORB=o=>io[o],IORW=o=>io[o]|io[o+1]<<8,IOWB=(o,v)=>{io[o]=v;if(o==0x4203){const r=io[0x4202]*v;io[0x4216]=r;io[0x4217]=r>>8}if(o==0x4206){const d=io[0x4204]|io[0x4205]<<8,q=v?d/v|0:65535,r=v?d%v:d;io[0x4214]=q;io[0x4215]=q>>8;io[0x4216]=r;io[0x4217]=r>>8}},IOWW=(o,v)=>{IOWB(o,v&255);IOWB(o+1,v>>8)};
const PUSHB=v=>{w[S]=v;S--},PUSHW=v=>{PUSHB(v>>8);PUSHB(v&255)},PULLB=()=>w[++S],PULLW=()=>{const l=PULLB();return l|PULLB()<<8};
const RUIM=p=>{throw new Error("ruim "+p.toString(16))},DBX=b=>{DBV=b;const n=DB0<0x40?(b&0x7F)<0x40:b==DB0;if(!n)throw new Error("banco "+b.toString(16))},MOVE=(s,d,k)=>{let n=(AH<<8|AL)+1;while(n--){w[U((d&1)<<16|Y)]=G(s<<16|X);X=X+k&65535;Y=Y+k&65535}};

let GI=0; const FT=fs.readFileSync(gen,"utf8").replaceAll("for(;;)switch(pc){","for(;;)switch(GI++>4e5?(()=>{throw new Error('laco sem fim')})():pc){");
const copia=c=>{const d=Object.create(Cpu.prototype);for(const k in c)d[k]=ArrayBuffer.isView(c[k])?c[k].slice():c[k];return d};
const alvo=parseInt(raiz.slice(2,8),16), SV=0xC10003, MSG=0xCD0021, AV=0xCD0033, CT=0xC28002, FIMS=[0xC10006,0xCFFBE5];
// botoes: os mesmos nos dois, em funcao do quadro desde a partida
let r=(+SEM||1)>>>0; const R=n=>{r=(Math.imul(r,1103515245)+12345)>>>0;return (r>>>16)%n}; const BT=[];
for(let q=0;q<60000;q++){const t=q%14<4; if(q%14==0){const k=R(12);BT.push(k<6?0x0080:k<7?0x0400:k<8?0x0800:k<9?0x0200:k<10?0x0100:k<11?0x8000:0)} else BT.push(t?BT[q-q%14]:0)}
const poe_bt=(c,q0)=>{const b=BT[c.quadro-q0]||0;c.io[0x4218]=b&255;c.io[0x4219]=b>>8;c.io[0x4212]=0};
const a=new Cpu(pre); let n=0; if(process.env.DIR)a.fim=c=>{c.io[0x4219]=parseInt(process.env.DIR,16);c.io[0x4218]=0}; while((a.PB<<16|a.PC)!=alvo&&n++<2e7)a.passo(); if(n>=2e7){console.log(pre,"nao chegou na funcao");process.exit(1)}
const b=copia(a), q0=a.quadro; a.fim=c=>poe_bt(c,q0); b.fim=c=>poe_bt(c,q0); w=b.w; io=b.io; 
const FECHA=0xC1FFF0; // endereco de volta falso
let nmiS=0; a.intr=function(v){nmiS=this.S;Cpu.prototype.intr.call(this,v)}; let acabou=0; const S0=a.S;
const cortes={[SV]:'servico',[MSG]:'mensagem',[AV]:'aviso',[CT]:'le_controle'};
// original: anda ate a proxima chamada cortada; devolve qual e quanto tempo passou
function andaA(){const c0=a.cy;for(let k=0;k<2e7;k++){const p=a.PB<<16|a.PC;if(nmiS){if(a.S<nmiS){a.passo();continue}nmiS=0}if(FIMS.includes(p))return{f:'fim',cy:a.cy-c0};if(cortes[p])return{f:cortes[p],cy:a.cy-c0,A:a.A,X:a.X,Y:a.Y};a.passo()}throw new Error('original parado')}
function voltaA(){const s=a.S,rtl=(a.PB<<16|a.PC)!=SV;const alvoS=s+(rtl?3:2);let k=0;while(a.S<alvoS){a.passo();if(++k>4e7)throw new Error('servico nao volta')}}
let LACO=0,LB_=0;for(let i=0;i<0x400000;i++)if(ROM[i]==0x80&&ROM[i+1]==0xFE){LACO=i&0xFFFF;LB_=i>>16|0xC0;break}
const T=c=>(c.quadro*262+(c.line+37)%262)*1364+c.hc; let feitos=0,difs=0; const LOG={};
class Fim extends Error{}
function corte(nome,end){
 const e=andaA(); feitos++; LOG[nome+(nome=='servico'?AL:'')]=(LOG[nome+(nome=='servico'?AL:'')]||0)+1;
 if(e.f!=nome){console.log('ORDEM: original',e.f,'traduzido',nome,'no',feitos);throw new Fim('ordem')}
 // tempo: b fica parado o que o original gastou nas regras (com as interrupcoes)
 const sv=[b.PB,b.PC,b.A,b.X,b.Y,b.S,b.DB,b.D,b.getP()]; b.S=S-0x40; b.setP(0x20); b.PB=LB_; b.PC=LACO; const ta=T(a); while(T(b)<ta||b.PC!=LACO||b.PB!=LB_)b.passo();
 const d=[];for(let i=0;i<0x20000;i++)if(a.w[i]!=b.w[i]&&!(i>=0x500&&i<0x800)&&!(i>=0xCC60&&i<0xCC90))d.push(i);
 if(d.length){difs++;if(difs<=6)console.log('DIF no',feitos,nome,AL,'quadro',a.quadro-q0,d.length,d.slice(0,12).map(i=>i.toString(16)+':'+a.w[i].toString(16)+'/'+b.w[i].toString(16)).join(' '))}
 if(difs>5||feitos>=+NS)throw new Fim('fim');
 voltaA();
 b.S=S; b.DB=0x7E; b.D=0; b.A=AH<<8|AL; b.X=X; b.Y=Y; b.setP(0x20); const longa=nome!='servico'; if(longa){b.push(0xC1)} b.push16(0xFFEF); b.PB=end>>16; b.PC=end&0xFFFF; const s1=b.S+(longa?3:2);
 let k=0; while(b.S<s1){b.passo();if(++k>4e7)throw new Error('servico b nao volta')}
 AL=b.A&255;AH=b.A>>8;X=b.X;Y=b.Y;gC=b.C;gZ=b.Z?0:1;gN=b.N;gV=b.V; GI=0;
}

const servico=()=>corte('servico',SV),mensagem=()=>corte('mensagem',MSG),aviso=()=>corte('aviso',AV),le_controle=()=>corte('le_controle',CT),fim_luta=()=>{const e=andaA();acabou=1;console.log('fim da luta; original:',e.f)};
S=a.S;A=a.A;AL=A&255;AH=A>>8;X=a.X;Y=a.Y;gC=a.C;gZ=a.Z?0:1;gN=a.N;gV=a.V;
const t0=Date.now(); try{eval(FT+"\n"+raiz+"()")}catch(e){if(!(e instanceof Fim))console.log('PAROU',e.message,'no',feitos)}
console.log(pre.split('/').pop(),'servicos',feitos,'com diferenca',difs,'quadros',a.quadro-q0,acabou?'luta terminou':'',JSON.stringify(LOG),(Date.now()-t0)/1000+'s');
if(process.env.USO){const f=v=>{const o=[];for(let i=0;i<v.length;i++)if(v[i])o.push(i);return o};fs.writeFileSync(process.env.USO,JSON.stringify({w:f(USW),r:f(USR)}))}
