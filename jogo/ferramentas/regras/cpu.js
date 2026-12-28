// 65816 do SNES em JavaScript: roda a logica original a partir de um estado real; conta trabalho e memoria usada
const fs=require("fs");
const ROM=fs.readFileSync("dados_privados/rom.sfc");
class Cpu{
 constructor(pre){
  this.w=new Uint8Array(fs.readFileSync(pre+".wram")); this.sr=new Uint8Array(8192); const s=fs.readFileSync(pre+".sra"); this.sr.set(s.subarray(0,8192));
  this.io=new Uint8Array(fs.readFileSync(pre+".fil")); const j=JSON.parse(fs.readFileSync(pre+".json"));
  Object.assign(this,{A:j.A,X:j.X,Y:j.Y,D:j.D,S:j.S,PC:j.PC,PB:j.PB,DB:j.DB}); this.setP(j.P&255);
  this.cy=0; this.line=225; this.hc=0; this.nmi=false; this.quadro=0; this.n=0; this.wmadd=0; this.irqf=0; this.rdnmi=0; this.apu=this.io.slice(0x2140,0x2144);
  this.exec=new Uint32Array(0x400000); this.cyc=new Float64Array(0x400000); this.lido=new Uint8Array(0x20000); this.escr=new Uint8Array(0x20000); this.dma=0; this.mul=0; this.bank=0; this.larg=new Uint8Array(0x400000); this.marca=0;
 }
 setP(p){this.N=p>>7&1;this.V=p>>6&1;this.M=p>>5&1;this.XF=p>>4&1;this.DF=p>>3&1;this.I=p>>2&1;this.Z=p>>1&1;this.C=p&1; if(this.XF){this.X&=255;this.Y&=255}}
 getP(){return this.N<<7|this.V<<6|this.M<<5|this.XF<<4|this.DF<<3|this.I<<2|this.Z<<1|this.C}
 rd(a){a&=0xFFFFFF; const b=a>>16,o=a&0xFFFF;
  if((b&0xFE)==0x7E){this.cy+=8; const i=a&0x1FFFF; this.lido[i]=1; return this.w[i]}
  if(b&0x40||o>=0x8000){this.cy+=(b&0x80)?6:8; return ROM[a&0x3FFFFF]}
  if(o<0x2000){this.cy+=8; this.lido[o]=1; return this.w[o]}
  if(o<0x6000){this.cy+=6; return this.ior(o)}
  this.cy+=8; return (b&0x3F)>=0x30?this.sr[o&0x1FFF]:0}
 wr(a,v){a&=0xFFFFFF; const b=a>>16,o=a&0xFFFF;
  if((b&0xFE)==0x7E){this.cy+=8; const i=a&0x1FFFF; this.escr[i]=1; this.w[i]=v; return}
  if(b&0x40||o>=0x8000){this.cy+=6;return}
  if(o<0x2000){this.cy+=8; this.escr[o]=1; this.w[o]=v; return}
  if(o<0x6000){this.cy+=6; this.iow(o,v); return}
  this.cy+=8; if((b&0x3F)>=0x30)this.sr[o&0x1FFF]=v}
 ior(o){ if(o>=0x2140&&o<0x2180)return this.apu[o&3]; if(o==0x2180){const v=this.w[this.wmadd];this.wmadd=this.wmadd+1&0x1FFFF;return v}
  if(o>=0x2134&&o<=0x2136)return this.mpy>>(8*(o-0x2134))&255; if(o==0x213F)return 0; if(o==0x2137)return 0; if(o==0x213D)return this.line&255; if(o==0x213C)return 40;
  if(o==0x4210){const v=this.rdnmi|2;this.rdnmi=0;return v} if(o==0x4211){const v=this.irqf;this.irqf=0;return v}
  if(o==0x4212)return (this.line>=225?0x80:0)|(this.hc>1096?0x40:0); return this.io[o]}
 iow(o,v){ if(o>=0x2140&&o<0x2180){this.apu[o&3]=v;return} this.io[o]=v;
  if(o==0x211B||o==0x211C){ if(o==0x211B){this.m7=(v<<8|(this.m7l||0));this.m7l=v}else{const s=(this.m7<<16>>16)*(v<<24>>24);this.mpy=s&0xFFFFFF;this.m7l=v}}
  if(o==0x2180){this.escr[this.wmadd]=1;this.w[this.wmadd]=v;this.wmadd=this.wmadd+1&0x1FFFF} if(o==0x2181)this.wmadd=this.wmadd&0x1FF00|v; if(o==0x2182)this.wmadd=this.wmadd&0x100FF|v<<8; if(o==0x2183)this.wmadd=this.wmadd&0xFFFF|(v&1)<<16;
  if(o==0x4203){const r=this.io[0x4202]*v;this.io[0x4216]=r&255;this.io[0x4217]=r>>8;this.mul++}
  if(o==0x4206){const d=this.io[0x4204]|this.io[0x4205]<<8;const q=v?d/v|0:0xFFFF,r=v?d%v:d;this.io[0x4214]=q&255;this.io[0x4215]=q>>8;this.io[0x4216]=r&255;this.io[0x4217]=r>>8;this.mul++}
  if(o==0x420B)for(let c=0;c<8;c++)if(v>>c&1)this.fazdma(c)}
 fazdma(c){const p=0x4300+c*16,i=this.io,t=i[p],bb=i[p+1]; let a=i[p+2]|i[p+3]<<8,n=i[p+5]|i[p+6]<<8;const bk=i[p+4]<<16; if(!n)n=0x10000; const st=t&8?0:t&16?-1:1,cy=this.cy,pt=[[0],[0,1],[0,0],[0,0,1,1],[0,1,2,3],[0,1,0,1],[0,0],[0,0,1,1]][t&7]; this.dma+=n;
  for(let k=0;k<n;k++){const r=0x2100+(bb+pt[k%pt.length]&255); if(t&128)this.wr(bk|a,this.ior(r)); else if(r==0x2180)this.iow(r,this.rd(bk|a)); a=a+st&0xFFFF}
  i[p+2]=a&255;i[p+3]=a>>8;i[p+5]=i[p+6]=0; this.cy=cy+n*8}
 f8(){const v=this.rd(this.PB<<16|this.PC);this.PC=this.PC+1&0xFFFF;return v} f16(){const l=this.f8();return l|this.f8()<<8} f24(){const l=this.f16();return l|this.f8()<<16}
 r16(a){const l=this.rd(a);return l|this.rd(a+1)<<8} r16b(a){const l=this.rd(a&0xFFFF);return l|this.rd(a+1&0xFFFF)<<8} w16(a,v){this.wr(a,v&255);this.wr(a+1,v>>8)}
 push(v){this.wr(this.S,v);this.S=this.S-1&0xFFFF} pull(){this.S=this.S+1&0xFFFF;return this.rd(this.S)} push16(v){this.push(v>>8);this.push(v&255)} pull16(){const l=this.pull();return l|this.pull()<<8}
 ea(m){const db=this.DB<<16; switch(m){
  case"d":return this.f8()+this.D&0xFFFF; case"dx":return this.f8()+this.D+this.X&0xFFFF; case"dy":return this.f8()+this.D+this.Y&0xFFFF;
  case"a":return db|this.f16(); case"ax":return(db|this.f16())+this.X&0xFFFFFF; case"ay":return(db|this.f16())+this.Y&0xFFFFFF; case"l":return this.f24(); case"lx":return this.f24()+this.X&0xFFFFFF;
  case"(d)":return db|this.r16b(this.f8()+this.D); case"(dx)":return db|this.r16b(this.f8()+this.D+this.X); case"(d)y":return(db|this.r16b(this.f8()+this.D))+this.Y&0xFFFFFF;
  case"[d]":{const p=this.f8()+this.D&0xFFFF;return this.r16b(p)|this.rd(p+2&0xFFFF)<<16} case"[d]y":{const p=this.f8()+this.D&0xFFFF;return(this.r16b(p)|this.rd(p+2&0xFFFF)<<16)+this.Y&0xFFFFFF}
  case"s":return this.f8()+this.S&0xFFFF; case"(s)y":return(db|this.r16b(this.f8()+this.S))+this.Y&0xFFFFFF}}
 nz(v,b){if(b){this.N=v>>7&1;this.Z=+((v&255)==0)}else{this.N=v>>15&1;this.Z=+((v&0xFFFF)==0)}}
 lA(){return this.M?this.A&255:this.A} sA(v){if(this.M)this.A=this.A&0xFF00|v&255;else this.A=v&0xFFFF;this.nz(v,this.M)}
 rm(a){return this.M?this.rd(a):this.r16(a)} wm(a,v){if(this.M)this.wr(a,v&255);else this.w16(a,v&0xFFFF)} rx(a){return this.XF?this.rd(a):this.r16(a)} wx(a,v){if(this.XF)this.wr(a,v&255);else this.w16(a,v)}
 im(){return this.M?this.f8():this.f16()} ix(){return this.XF?this.f8():this.f16()}
 adc(v){const b=this.M,mx=b?0xFF:0xFFFF,sg=b?0x80:0x8000,a=this.lA();let r;if(this.DF){let c=this.C;r=0;for(let k=0;k<(b?2:4);k++){let d=(a>>4*k&15)+(v>>4*k&15)+c;c=+(d>9);if(c)d-=10;r|=(d&15)<<4*k}this.C=c}else{r=a+v+this.C;this.C=+(r>mx);this.V=+((~(a^v)&(a^r)&sg)!=0)}this.sA(r&mx)}
 sbc(v){const b=this.M,mx=b?0xFF:0xFFFF; if(this.DF){const a=this.lA();let c=1-this.C,r=0;for(let k=0;k<(b?2:4);k++){let d=(a>>4*k&15)-(v>>4*k&15)-c;c=+(d<0);if(c)d+=10;r|=(d&15)<<4*k}this.C=1-c;this.sA(r)}else this.adc(v^mx)}
 cmp(a,v,b){const mx=b?0xFF:0xFFFF;this.C=+(a>=v);this.nz(a-v&mx,b)}
 alu(g,v){switch(g){case 0:this.sA(this.lA()|v);break;case 1:this.sA(this.lA()&v);break;case 2:this.sA(this.lA()^v);break;case 3:this.adc(v);break;case 5:this.sA(v);break;case 6:this.cmp(this.lA(),v,this.M);break;case 7:this.sbc(v)}}
 rmw(m,k){const a=m?this.ea(m):0,b=this.M,mx=b?0xFF:0xFFFF,sg=b?0x80:0x8000;let v=m?this.rm(a):this.lA(),r;this.cy+=6;
  switch(k){case"asl":this.C=+((v&sg)!=0);r=v<<1&mx;break;case"lsr":this.C=v&1;r=v>>1;break;case"rol":r=(v<<1|this.C)&mx;this.C=+((v&sg)!=0);break;case"ror":r=v>>1|(this.C?sg:0);this.C=v&1;break;case"inc":r=v+1&mx;break;case"dec":r=v-1&mx;break;
   case"tsb":this.Z=+((v&this.lA())==0);this.wm(a,v|this.lA());return;case"trb":this.Z=+((v&this.lA())==0);this.wm(a,v&~this.lA()&mx);return}
  this.nz(r,b); if(m)this.wm(a,r); else if(b)this.A=this.A&0xFF00|r;else this.A=r}
 br(c){const d=this.f8()<<24>>24;if(c){this.PC=this.PC+d&0xFFFF;this.cy+=6}}
 bit(v){const b=this.M;this.Z=+((v&this.lA())==0);this.N=v>>(b?7:15)&1;this.V=v>>(b?6:14)&1}
 intr(vec){this.push(this.PB);this.push16(this.PC);this.push(this.getP());this.I=1;this.DF=0;this.PB=0;this.PC=ROM[vec]|ROM[vec+1]<<8}
 passo(){
  const pc0=(this.PB<<16|this.PC),pr=pc0&0x3FFFFF,c0=this.cy; this.n++; if((pc0>>16&0x40)||this.PC>=0x8000){this.exec[pr]++;this.larg[pr]|=1<<(this.M*2+this.XF)}
  const op=this.f8(),lo=op&31,g=op>>5; let t;
  if(op!=0x89&&((op&3)==1&&lo!=0x1B&&lo!=0x0B||(op&3)==3&&lo!=0x0B&&lo!=0x1B||lo==0x12)){
   const M={1:"(dx)",3:"s",5:"d",7:"[d]",0xD:"a",0xF:"l",0x11:"(d)y",0x12:"(d)",0x13:"(s)y",0x15:"dx",0x17:"[d]y",0x19:"ay",0x1D:"ax",0x1F:"lx"}[lo];
   if(lo==9)this.alu(g,this.im()); else{const a=this.ea(M); if(g==4)this.wm(a,this.lA());else this.alu(g,this.rm(a))}}
  else switch(op){
  case 0x08:this.push(this.getP());break;case 0x28:this.setP(this.pull());break;case 0x0B:this.push16(this.D);break;case 0x2B:this.D=this.pull16();this.nz(this.D,0);break;
  case 0x48:this.M?this.push(this.A&255):this.push16(this.A);break;case 0x68:this.sA(this.M?this.pull():this.pull16());break;case 0xDA:this.XF?this.push(this.X):this.push16(this.X);break;case 0x5A:this.XF?this.push(this.Y):this.push16(this.Y);break;
  case 0xFA:this.X=this.XF?this.pull():this.pull16();this.nz(this.X,this.XF);break;case 0x7A:this.Y=this.XF?this.pull():this.pull16();this.nz(this.Y,this.XF);break;
  case 0x4B:this.push(this.PB);break;case 0x8B:this.push(this.DB);break;case 0xAB:this.DB=this.pull();this.nz(this.DB,1);break;
  case 0x04:this.rmw("d","tsb");break;case 0x0C:this.rmw("a","tsb");break;case 0x14:this.rmw("d","trb");break;case 0x1C:this.rmw("a","trb");break;
  case 0x06:this.rmw("d","asl");break;case 0x0A:this.rmw(0,"asl");break;case 0x0E:this.rmw("a","asl");break;case 0x16:this.rmw("dx","asl");break;case 0x1E:this.rmw("ax","asl");break;
  case 0x26:this.rmw("d","rol");break;case 0x2A:this.rmw(0,"rol");break;case 0x2E:this.rmw("a","rol");break;case 0x36:this.rmw("dx","rol");break;case 0x3E:this.rmw("ax","rol");break;
  case 0x46:this.rmw("d","lsr");break;case 0x4A:this.rmw(0,"lsr");break;case 0x4E:this.rmw("a","lsr");break;case 0x56:this.rmw("dx","lsr");break;case 0x5E:this.rmw("ax","lsr");break;
  case 0x66:this.rmw("d","ror");break;case 0x6A:this.rmw(0,"ror");break;case 0x6E:this.rmw("a","ror");break;case 0x76:this.rmw("dx","ror");break;case 0x7E:this.rmw("ax","ror");break;
  case 0xC6:this.rmw("d","dec");break;case 0x3A:this.rmw(0,"dec");break;case 0xCE:this.rmw("a","dec");break;case 0xD6:this.rmw("dx","dec");break;case 0xDE:this.rmw("ax","dec");break;
  case 0xE6:this.rmw("d","inc");break;case 0x1A:this.rmw(0,"inc");break;case 0xEE:this.rmw("a","inc");break;case 0xF6:this.rmw("dx","inc");break;case 0xFE:this.rmw("ax","inc");break;
  case 0x10:this.br(!this.N);break;case 0x30:this.br(this.N);break;case 0x50:this.br(!this.V);break;case 0x70:this.br(this.V);break;case 0x80:this.br(1);break;case 0x90:this.br(!this.C);break;case 0xB0:this.br(this.C);break;case 0xD0:this.br(!this.Z);break;case 0xF0:this.br(this.Z);break;
  case 0x82:t=this.f16();this.PC=this.PC+t&0xFFFF;break;
  case 0x18:this.C=0;break;case 0x38:this.C=1;break;case 0x58:this.I=0;break;case 0x78:this.I=1;break;case 0xB8:this.V=0;break;case 0xD8:this.DF=0;break;case 0xF8:this.DF=1;break;case 0xEA:case 0x42:if(op==0x42)this.f8();break;
  case 0xC2:this.setP(this.getP()&~this.f8());break;case 0xE2:this.setP(this.getP()|this.f8());break;
  case 0x20:t=this.f16();this.push16(this.PC-1&0xFFFF);this.PC=t;break;case 0x22:t=this.f24();this.push(this.PB);this.push16(this.PC-1&0xFFFF);this.PC=t&0xFFFF;this.PB=t>>16;break;
  case 0x60:this.PC=this.pull16()+1&0xFFFF;this.cy+=12;break;case 0x6B:this.PC=this.pull16()+1&0xFFFF;this.PB=this.pull();break;case 0x40:this.setP(this.pull());this.PC=this.pull16();this.PB=this.pull();break;
  case 0x4C:this.PC=this.f16();break;case 0x5C:t=this.f24();this.PC=t&0xFFFF;this.PB=t>>16;break;case 0x6C:this.PC=this.r16b(this.f16());break;case 0x7C:t=this.f16()+this.X&0xFFFF;this.PC=this.r16(this.PB<<16|t);break;
  case 0xDC:t=this.f16();{const l=this.r16b(t);this.PB=this.rd(t+2&0xFFFF);this.PC=l}break;case 0xFC:t=this.f16();this.push16(this.PC-1&0xFFFF);this.PC=this.r16(this.PB<<16|(t+this.X&0xFFFF));break;
  case 0x44:case 0x54:{const d=this.f8(),s=this.f8(),k=op==0x54?1:-1,mx=this.XF?255:0xFFFF;this.DB=d;this.wr(d<<16|this.Y,this.rd(s<<16|this.X));this.X=this.X+k&mx;this.Y=this.Y+k&mx;this.A=this.A-1&0xFFFF;if(this.A!=0xFFFF)this.PC=this.PC-3&0xFFFF;this.cy+=12;break}
  case 0x64:this.wm(this.ea("d"),0);break;case 0x74:this.wm(this.ea("dx"),0);break;case 0x9C:this.wm(this.ea("a"),0);break;case 0x9E:this.wm(this.ea("ax"),0);break;
  case 0x84:this.wx(this.ea("d"),this.Y);break;case 0x94:this.wx(this.ea("dx"),this.Y);break;case 0x8C:this.wx(this.ea("a"),this.Y);break;case 0x86:this.wx(this.ea("d"),this.X);break;case 0x96:this.wx(this.ea("dy"),this.X);break;case 0x8E:this.wx(this.ea("a"),this.X);break;
  case 0xA0:this.Y=this.ix();this.nz(this.Y,this.XF);break;case 0xA4:case 0xB4:case 0xAC:case 0xBC:this.Y=this.rx(this.ea({0xA4:"d",0xB4:"dx",0xAC:"a",0xBC:"ax"}[op]));this.nz(this.Y,this.XF);break;
  case 0xA2:this.X=this.ix();this.nz(this.X,this.XF);break;case 0xA6:case 0xB6:case 0xAE:case 0xBE:this.X=this.rx(this.ea({0xA6:"d",0xB6:"dy",0xAE:"a",0xBE:"ay"}[op]));this.nz(this.X,this.XF);break;
  case 0xC0:this.cmp(this.Y,this.ix(),this.XF);break;case 0xC4:this.cmp(this.Y,this.rx(this.ea("d")),this.XF);break;case 0xCC:this.cmp(this.Y,this.rx(this.ea("a")),this.XF);break;
  case 0xE0:this.cmp(this.X,this.ix(),this.XF);break;case 0xE4:this.cmp(this.X,this.rx(this.ea("d")),this.XF);break;case 0xEC:this.cmp(this.X,this.rx(this.ea("a")),this.XF);break;
  case 0x89:this.Z=+((this.im()&this.lA())==0);break;case 0x24:this.bit(this.rm(this.ea("d")));break;case 0x34:this.bit(this.rm(this.ea("dx")));break;case 0x2C:this.bit(this.rm(this.ea("a")));break;case 0x3C:this.bit(this.rm(this.ea("ax")));break;
  case 0x88:this.Y=this.Y-1&(this.XF?255:0xFFFF);this.nz(this.Y,this.XF);break;case 0xC8:this.Y=this.Y+1&(this.XF?255:0xFFFF);this.nz(this.Y,this.XF);break;case 0xCA:this.X=this.X-1&(this.XF?255:0xFFFF);this.nz(this.X,this.XF);break;case 0xE8:this.X=this.X+1&(this.XF?255:0xFFFF);this.nz(this.X,this.XF);break;
  case 0x8A:this.sA(this.X);break;case 0x98:this.sA(this.Y);break;case 0xAA:this.X=this.XF?this.A&255:this.A;this.nz(this.X,this.XF);break;case 0xA8:this.Y=this.XF?this.A&255:this.A;this.nz(this.Y,this.XF);break;
  case 0x9B:this.Y=this.X;this.nz(this.Y,this.XF);break;case 0xBB:this.X=this.Y;this.nz(this.X,this.XF);break;case 0x9A:this.S=this.X;break;case 0xBA:this.X=this.XF?this.S&255:this.S;this.nz(this.X,this.XF);break;
  case 0x1B:this.S=this.A;break;case 0x3B:this.A=this.S;this.nz(this.A,0);break;case 0x5B:this.D=this.A;this.nz(this.D,0);break;case 0x7B:this.A=this.D;this.nz(this.A,0);break;
  case 0xEB:this.A=(this.A&255)<<8|this.A>>8;this.nz(this.A&255,1);break;case 0xFB:t=this.C;this.C=0;break;case 0xF4:this.push16(this.f16());break;case 0xD4:this.push16(this.r16b(this.f8()+this.D));break;case 0x62:t=this.f16();this.push16(this.PC+t&0xFFFF);break;
  case 0xCB:this.PC=this.PC-(this.espera?0:1)&0xFFFF;break;
  default:throw new Error("op "+op.toString(16)+" em "+pc0.toString(16))}
  this.cy+=3; const d=this.cy-c0; this.cyc[pr]+=d; this.hc+=d;
  while(this.hc>=1364){this.hc-=1364;this.line++;
   if(this.line==262){this.line=0;this.rdnmi=0} if(this.line==225){this.rdnmi=0x80;this.quadro++;if(this.fim)this.fim(this);if(this.io[0x4200]&0x80){if(this.PC<0x10000&&ROM[(this.PB<<16|this.PC)&0x3FFFFF]==0xCB)this.PC=this.PC+1&0xFFFF;this.intr(0xFFEA)}}
   if((this.io[0x4200]&0x30)&&this.line==(this.io[0x4209]|(this.io[0x420A]&1)<<8)&&(this.io[0x4200]&0x20)){this.irqf=0x80;this.pend=1}}
  if(this.pend&&!this.I&&this.irqf){this.pend=0;this.intr(0xFFEE)}
 }}
module.exports={Cpu,ROM};
