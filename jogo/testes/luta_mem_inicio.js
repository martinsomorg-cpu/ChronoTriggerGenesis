// Memoria do SNES na luta logo depois da preparacao (servico 0) e no comeco da rodada n: o gabarito de regras_prepara (src/regras.c).
// uso: DIR=1 node testes/luta_mem_inicio.js <estado pre> <saida.json> [servicos depois do 0]
const fs=require("fs"),{Cpu}=require("../ferramentas/regras/cpu.js"); const [,,pre,sai,N]=process.argv;
const a=new Cpu(pre); let n=0; const d=parseInt(process.env.DIR||'0',16); a.fim=c=>{c.io[0x4219]=d;c.io[0x4218]=0;c.io[0x4212]=0};
const ate=f=>{for(let k=0;k<6e7;k++){if(f())return;a.passo()}throw new Error('nao chegou')};
ate(()=>(a.PB<<16|a.PC)==0xC18006); const antes=Buffer.from(a.w).toString('base64');
let r=[],s; ate(()=>(a.PB<<16|a.PC)==0xC10003); console.log('servico',a.A&255); s=a.S; a.passo(); ate(()=>a.S>=s+2); const dep=Buffer.from(a.w).toString('base64');
for(let i=0;i<(+N||0);i++){ate(()=>(a.PB<<16|a.PC)==0xC10003);r.push([a.A&255,a.quadro]); s=a.S;a.passo();ate(()=>a.S>=s+2)}
console.log(JSON.stringify(r).slice(0,300)); fs.writeFileSync(sai,JSON.stringify({antes,depois0:dep,fim:Buffer.from(a.w).toString('base64')}));
