# Replace header string-table entries in a Starfield NIF: nif_replace_string.py in out old=new [old=new ...]
import struct,sys
d=bytearray(open(sys.argv[1],'rb').read())
reps=dict(a.split('=',1) for a in sys.argv[3:])
p=d.index(b'\n')+1
ver,end,uv,nb=struct.unpack_from('<IBII',d,p);p+=13
bsv=struct.unpack_from('<I',d,p)[0];p+=4
def s8():
    global p;n=d[p];p+=1;p+=n
s8()
if bsv>130: p+=4
s8();s8()
nt=struct.unpack_from('<H',d,p)[0];p+=2
for i in range(nt):
    n=struct.unpack_from('<I',d,p)[0];p+=4+n
p+=2*nb+4*nb
nspos=p
ns,ml=struct.unpack_from('<II',d,p);p+=8
out=bytearray();found=set();strs=[]
for i in range(ns):
    n=struct.unpack_from('<I',d,p)[0];s=d[p+4:p+4+n].decode('latin1');p+=4+n
    if s in reps: found.add(s); s=reps[s]
    strs.append(s); b=s.encode('latin1'); out+=struct.pack('<I',len(b))+b
rest=d[p:]
hdr=d[:nspos]
newml=max(len(s) for s in strs)
res=hdr+struct.pack('<II',ns,newml)+out+rest
for k in reps:
    print(('OK  ' if k in found else 'MISSING ')+k+' -> '+reps[k])
if len(found)!=len(reps): sys.exit(1)
open(sys.argv[2],'wb').write(res)
