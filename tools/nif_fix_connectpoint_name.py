# Fix plugin exporter bug: BSConnectPoint::Children loses its "CPT" name string.
# Appends "CPT" to the string table and points the Children block's name at it.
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
bs=struct.unpack_from(f'<{nb}I',d,p);p+=4*nb
nspos=p
ns,ml=struct.unpack_from('<II',d,p);p+=8
strs=[]
for i in range(ns):
    n=struct.unpack_from('<I',d,p)[0];p+=4;strs.append(d[p:p+n].decode('latin1'));p+=n
endstr=p
ng=struct.unpack_from('<I',d,p)[0];p+=4+4*ng
o=p;cb=None
for i in range(nb):
    if types[bt[i]]=='BSConnectPoint::Children': cb=o
    o+=bs[i]
if cb is None: print('no Children block'); open(sys.argv[2],'wb').write(d); sys.exit()
cur=struct.unpack_from('<i',d,cb)[0]
print('Children name currently:',strs[cur] if 0<=cur<len(strs) else cur)
if 'CPT' in strs:
    idx=strs.index('CPT')
else:
    idx=ns
    struct.pack_into('<II',d,nspos,ns+1,max(ml,3))
    ins=struct.pack('<I',3)+b'CPT'
    d[endstr:endstr]=ins; cb+=len(ins)
struct.pack_into('<i',d,cb,idx)
print('Children name now: CPT (index',idx,')')
open(sys.argv[2],'wb').write(d)
