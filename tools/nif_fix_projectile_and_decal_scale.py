import struct,sys
exec(open('/tmp/nif/n.py').read().split('def show')[0].replace("d=open(sys.argv[1],'rb').read()","d=bytearray(open(sys.argv[1],'rb').read())"))
def avo(i):
    t,o,sz=blocks[i]; q=o+4; ne=struct.unpack_from('<I',d,q)[0]; q+=4+4*ne+4+4; return q  # translation offset
for i,(t,n,tr,rot,sc,kids,ex) in info.items():
    if n=='ProjectileNode':
        q=avo(i); struct.pack_into('<3f',d,q,0.0,0.746,0.091); print('ProjectileNode ->',struct.unpack_from('<3f',d,q))
    if t=='BSGeometry' and abs(sc-1)>1e-3:
        q=avo(i)+12; r=struct.unpack_from('<9f',d,q)
        struct.pack_into('<9f',d,q,*[x/sc for x in r]); print(n,'rot fixed',[round(x,3) for x in struct.unpack_from('<9f',d,q)])
open(sys.argv[2],'wb').write(d)
