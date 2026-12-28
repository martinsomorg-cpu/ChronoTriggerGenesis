// Compressor no formato ZX0 (Einar Saukas, v2), escrito do zero: a escolha e exata em custo de bits para (posicao, ultima distancia).  node zx0.js ENTRADA SAIDA [janela]
const fs=require('fs'); const D=fs.readFileSync(process.argv[2]), N=D.length, W=Math.min(+(process.argv[4]||32640),32640);
const G=v=>{let b=1; while(v>1){v>>=1;b+=2} return b};
const g=new Uint8Array(65537); for(let i=1;i<65537;i++) g[i]=G(i);
// programacao dinamica como a do zx0.c: por distancia guarda o melhor estado que terminou em copia com ela, e o que terminou em literal
class B{constructor(bits,i,off,ch){this.b=bits;this.i=i;this.o=off;this.c=ch}}
const LL=new Array(W+1).fill(null), LM=new Array(W+1).fill(null), ML=new Int32Array(W+1), OPT=new Array(N).fill(null); LM[1]=new B(-1,-1,1,null);
const BL=new Int32Array(N+2); BL[2]=2;
for(let i=0;i<N;i++){
  let bs=2; const mo=i>W?W:i<1?1:i; let best=null;
  for(let o=1;o<=mo;o++){
    if(i!==0 && i>=o && D[i]===D[i-o]){
      const ll=LL[o]; if(ll){const len=i-ll.i; const bits=ll.b+1+g[len]; const q=new B(bits,i,o,ll); LM[o]=q; if(!best||best.b>bits) best=q;}
      if(++ML[o]>1){
        if(bs<ML[o]){ let bits=OPT[i-BL[bs]].b+g[BL[bs]-1]; do{bs++; const b2=OPT[i-bs].b+g[bs-1]; if(b2<=bits){BL[bs]=bs;bits=b2}else BL[bs]=BL[bs-1];}while(bs<ML[o]); }
        const len=BL[ML[o]]; const bits=OPT[i-len].b+8+g[((o-1)>>7)+1]+g[len-1];
        if(!LM[o]||LM[o].i!==i||LM[o].b>bits){const q=new B(bits,i,o,OPT[i-len]); LM[o]=q; if(!best||best.b>bits) best=q;}
      }
    } else { ML[o]=0; const lm=LM[o]; if(lm){const len=i-lm.i; const bits=lm.b+1+g[len]+len*8; const q=new B(bits,i,0,lm); LL[o]=q; if(!best||best.b>bits) best=q;} }
  }
  OPT[i]=best;
}
let L=[]; for(let p=OPT[N-1];p&&p.i>=0;p=p.c) L.push(p); L.reverse();
const out=[]; let bi=-1,mask=0,volta=true, ib=0; const by=v=>out.push(v), bit=v=>{ if(volta){ if(v) out[out.length-1]|=1; volta=false; return } if(!mask){mask=128;bi=out.length;out.push(0)} if(v) out[bi]|=mask; mask>>=1 };
const eg=(v,inv)=>{let i=2; while(i<=v) i<<=1; i>>=1; while((i>>=1)){ bit(0); bit(inv?!(v&i):!!(v&i)) } bit(1)};
let last=1, pos=0;
for(let k=0;k<L.length;k++){ const p=L[k], len=p.i-(k?L[k-1].i:-1);
  if(p.o===0){ if(k===0) volta=false; else bit(0); eg(len,false); for(let j=0;j<len;j++) by(D[pos++]); }
  else if(p.o===last && k>0 && L[k-1].o===0){ bit(0); eg(len,false); pos+=len }
  else { bit(1); eg(((p.o-1)>>7)+1,true); by((127-((p.o-1)&127))<<1); volta=true; eg(len-1,false); pos+=len; last=p.o }
}
bit(1); eg(256,true);
fs.writeFileSync(process.argv[3],Buffer.from(out)); console.log(N,out.length);
