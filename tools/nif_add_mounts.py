# Edit BSConnectPoint::Parents: add or move connect points.
# usage: python3 mounts.py in.nif out.nif "P-Scope=x,y,z" ["P-Muzzle=x,y,z" ...]
# Existing points with the same name are moved, new ones are added on the root node.
import struct,sys
d=bytearray(open(sys.argv[1],'rb').read())
p=d.index(b'\n')+1
ver,end,uv,nb=struct.unpack_from('<IBII',d,p);p+=13
bsv=struct.unpack_from('<I',d,p)[0];p+=4
def s8():
    global p;n=d[p];p+=1;p+=n
s8()
if bsv>130: p+=4
s8();s8()
nt=struct.unpack_from('<H',d,p)[0];p+=2
types=[]
for i in range(nt):
    n=struct.unpack_from('<I',d,p)[0];p+=4;types.append(d[p:p+n].decode());p+=n
bt=struct.unpack_from(f'<{nb}H',d,p);p+=2*nb
szpos=p
bs=list(struct.unpack_from(f'<{nb}I',d,p));p+=4*nb
ns,ml=struct.unpack_from('<II',d,p);p+=8
for i in range(ns):
    n=struct.unpack_from('<I',d,p)[0];p+=4+n
ng=struct.unpack_from('<I',d,p)[0];p+=4+4*ng
o=p;bi=None
for i in range(nb):
    if types[bt[i]]=='BSConnectPoint::Parents': bi=i;bo=o
    o+=bs[i]
assert bi is not None,'no Parents block'
blk=d[bo:bo+bs[bi]]
name=blk[:4];cnt=struct.unpack_from('<I',blk,4)[0];q=8;ents=[]
def rs(b,q):
    n=struct.unpack_from('<I',b,q)[0];return bytes(b[q+4:q+4+n]),q+4+n
for k in range(cnt):
    par,q=rs(blk,q);ch,q=rs(blk,q);rest=list(struct.unpack_from('<8f',blk,q));q+=32
    ents.append([par,ch,rest])
for arg in sys.argv[3:]:
    nm,xyz=arg.split('=');x,y,z=map(float,xyz.split(','))
    for e in ents:
        if e[1]==nm.encode():
            e[2][4:7]=[x,y,z];print('moved',nm,(x,y,z));break
    else:
        ents.append([b'',nm.encode(),[1,0,0,0,x,y,z,1]]);print('added',nm,(x,y,z))
nb_=bytearray(name)+struct.pack('<I',len(ents))
for par,ch,r in ents:
    nb_+=struct.pack('<I',len(par))+par+struct.pack('<I',len(ch))+ch+struct.pack('<8f',*r)
d[bo:bo+bs[bi]]=nb_
struct.pack_into('<I',d,szpos+4*bi,len(nb_))
open(sys.argv[2],'wb').write(d)
