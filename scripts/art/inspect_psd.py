from pathlib import Path as P
import json,struct,sys
def inspect(p):
 b=p.read_bytes()
 def u(i):return int.from_bytes(b[i:i+4],'big')
 if b[:6]!=b'8BPS\0\1':raise ValueError('PSD v1 required')
 i=26
 for _ in range(2):i+=4+u(i)
 a=dict(width=u(18),height=u(14),layers=[])
 if not u(i) or not u(i+4):return a
 count=abs(struct.unpack_from('>h',b,i+8)[0]);i+=10
 for z in range(count):
  rect=struct.unpack_from('>iiii',b,i);i+=18+6*int.from_bytes(b[i+16:i+18],'big')
  if b[i:i+4]!=b'8BIM':raise ValueError('bad layer record')
  mode=b[i+4:i+8].decode();opacity,clip,flag=b[i+8:i+11];i+=12
  end=i+4+u(i);i+=4
  mask=u(i)>0
  for _ in range(2):i+=4+u(i)
  name=b[i+1:i+1+b[i]].decode('latin1');i+=(b[i]+4)//4*4
  tags=[];fx=[]
  while i+12<=end and b[i:i+4] in (b'8BIM',b'8B64'):
   k=b[i+4:i+8].decode('latin1');size=u(i+8);i+=12;v=b[i:i+size];tags.append(k)
   if k=='luni':name=v[4:4+4*u(i)//2].decode('utf-16be','replace').strip('\x00')
   if k in ('lfx2','lmfx','lrFX'):
    for s in ['DrSh','IrSh','ebbl','FrFX','SoFi','GrFl','IrGl','OrGl','ChFX','patternFill','dropShadowMulti']:
     if s.encode() in v:fx.append(s)
   i+=size+size%2
  i=end
  a['layers'].append(dict(name=name,rect=rect,mode=mode,alpha=opacity,visible=not bool(flag&2),clip=bool(clip),mask=mask,effectKeys=sorted(set(fx)),tags=tags))
 return a
if __name__=='__main__':
 if len(sys.argv)!=2:sys.exit('Usage: inspect_psd.py FILE.psd')
 print(json.dumps(inspect(P(sys.argv[1])),ensure_ascii=False,indent=2))
