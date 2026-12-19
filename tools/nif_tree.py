import struct,sys
d=open(sys.argv[1],'rb').read()
p=d.index(b'\n')+1
ver,end,uv,nb=struct.unpack_from('<IBII',d,p);p+=13
bsv=struct.unpack_from('<I',d,p)[0];p+=4
def s8():
    global p;n=d[p];p+=1;s=d[p:p+n];p+=n;return s
s8();
if bsv>130: p+=4
s8();s8()

nt=struct.unpack_from('<H',d,p)[0];p+=2
types=[]
for i in range(nt):
    n=struct.unpack_from('<I',d,p)[0];p+=4;types.append(d[p:p+n].decode());p+=n
bt=struct.unpack_from(f'<{nb}H',d,p);p+=2*nb
bs=struct.unpack_from(f'<{nb}I',d,p);p+=4*nb
ns,ml=struct.unpack_from('<II',d,p);p+=8
strs=[]
for i in range(ns):
    n=struct.unpack_from('<I',d,p)[0];p+=4;strs.append(d[p:p+n].decode('latin1'));p+=n
ng=struct.unpack_from('<I',d,p)[0];p+=4+4*ng
blocks=[];o=p
for i in range(nb):
    blocks.append((types[bt[i]],o,bs[i]));o+=bs[i]
info={}
for i,(t,o,sz) in enumerate(blocks):
    if t in('NiNode','BSFadeNode','BSGeometry','BSLeafAnimNode','BSWeakReferenceNode','BSOrderedNode','NiBillboardNode','BSMultiBoundNode'):
        q=o;name=struct.unpack_from('<i',d,q)[0];q+=4
        ne=struct.unpack_from('<I',d,q)[0];q+=4;extras=struct.unpack_from(f'<{ne}i',d,q);q+=4*ne;q+=4
        fl=struct.unpack_from('<I',d,q)[0];q+=4
        tr=struct.unpack_from('<3f',d,q);q+=12;rot=struct.unpack_from('<9f',d,q);q+=36;sc=struct.unpack_from('<f',d,q)[0];q+=4;q+=4
        kids=[]
        if t!='BSGeometry':
            nc=struct.unpack_from('<I',d,q)[0];q+=4;kids=list(struct.unpack_from(f'<{nc}i',d,q))
        info[i]=(t,strs[name] if name>=0 else '',tr,rot,sc,kids,extras)
def show(i,dep=0):
    t,n,tr,rot,sc,kids,ex=info[i]
    r=[round(x,3) for x in rot]
    ident = r==[1,0,0,0,1,0,0,0,1]
    print('  '*dep+f'[{i}] {t} {n} T={tuple(round(x,4) for x in tr)} S={sc:.3f}'+('' if ident else f' R={r}')+ (f' extras={[blocks[e][0] for e in ex if e>=0]}' if ex else ''))
    for k in kids:
        if k in info: show(k,dep+1)
        elif k>=0: print('  '*(dep+1)+f'[{k}] {blocks[k][0]}')
show(0)
