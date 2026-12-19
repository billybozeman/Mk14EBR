import numpy as np, struct
from PIL import Image
def enc565(c):
    c=np.clip(np.rint(c),0,255).astype(np.uint32)
    return ((c[...,0]*31+127)//255<<11)|((c[...,1]*63+127)//255<<5)|((c[...,2]*31+127)//255)
def dec565(v):
    return np.stack([((v>>11)&31)*255/31,((v>>5)&63)*255/63,(v&31)*255/31],-1)
def encode_level(img):
    h,w,_=img.shape
    blk=img.reshape(h//4,4,w//4,4,3).transpose(0,2,1,3,4).reshape(-1,16,3).astype(np.float32)
    mean=blk.mean(1,keepdims=True); c=blk-mean
    cov=np.einsum('nki,nkj->nij',c,c)
    v=np.ones((len(blk),3),np.float32)
    for _ in range(8):
        v=np.einsum('nij,nj->ni',cov,v); v/=np.linalg.norm(v,axis=1,keepdims=True)+1e-9
    t=np.einsum('nki,ni->nk',c,v)
    lo=mean[:,0]+v*t.min(1,keepdims=True); hi=mean[:,0]+v*t.max(1,keepdims=True)
    c0=enc565(hi); c1=enc565(lo)
    sw=c0<c1; c0,c1=np.where(sw,c1,c0),np.where(sw,c0,c1)
    eq=c0==c1
    a=dec565(c0); b=dec565(c1)
    pal=np.stack([a,b,(2*a+b)/3,(a+2*b)/3],1)
    dist=((blk[:,:,None,:]-pal[:,None,:,:])**2).sum(-1)
    sel=dist.argmin(2).astype(np.uint32); sel[eq]=0
    bits=np.zeros(len(blk),np.uint32)
    for i in range(16): bits|=sel[:,i]<<(2*i)
    out=np.zeros((len(blk),8),np.uint8)
    out[:,0]=c0&255;out[:,1]=c0>>8;out[:,2]=c1&255;out[:,3]=c1>>8
    for i in range(4): out[:,4+i]=(bits>>(8*i))&255
    return out.tobytes()
def write_dds(png,path):
    im=Image.open(png).convert('RGB'); w,h=im.size
    levels=[];cw,ch=w,h; cur=im
    while True:
        a=np.array(cur)
        if cw<4 or ch<4:
            a=np.array(cur.resize((max(cw,4),max(ch,4)),Image.BOX))
        levels.append(encode_level(a))
        if cw==1 and ch==1: break
        cw,ch=max(1,cw//2),max(1,ch//2); cur=im.resize((cw,ch),Image.LANCZOS) if False else cur.resize((cw,ch),Image.BOX)
    hdr=bytearray(148)
    hdr[0:4]=b'DDS '
    struct.pack_into('<IIIIIII',hdr,4,124,0x1|0x2|0x4|0x1000|0x20000|0x80000,h,w,(w//4)*8*(h//4),0,len(levels))
    struct.pack_into('<II4s',hdr,76,32,0x4,b'DX10')
    struct.pack_into('<I',hdr,108,0x1000|0x400000|0x8)
    struct.pack_into('<IIIII',hdr,128,72,3,0,1,0)
    open(path,'wb').write(bytes(hdr)+b''.join(levels))
    return len(levels)
