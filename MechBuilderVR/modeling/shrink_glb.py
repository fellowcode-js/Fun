"""Shrink GLBs without changing format: round float vertex data to fewer mantissa bits (deflate-friendly),
re-lay buffer views, fix accessor min/max. Optional JPEG re-encode of embedded textures."""
import sys,json,struct,glob,os,io
import numpy as np
from PIL import Image
KBITS={'POSITION':7,'NORMAL':12,'TANGENT':12,'TEXCOORD':8,'COLOR':12}
def trunc(a,k):
    u=a.view(np.uint32)
    half=np.uint32(1<<(k-1)); mask=np.uint32((0xFFFFFFFF<<k)&0xFFFFFFFF)
    r=((u+half)&mask).astype(np.uint32)
    # keep finite
    bad=((r>>23)&0xFF)==0xFF
    r=np.where(bad,u,r)
    return r.view(np.float32)
def process(path,out,jpegq=None,posbits=None,terrain_pos=None):
    d=open(path,'rb').read()
    jl,_=struct.unpack('<II',d[12:20]); j=json.loads(d[20:20+jl]); binoff=28+jl
    binlen=struct.unpack('<I',d[20+jl:24+jl])[0]; b=bytearray(d[binoff:binoff+binlen])
    bv=j['bufferViews']; acc=j['accessors']
    done=set()
    for m in j.get('meshes',[]):
        for pr in m['primitives']:
            for name,ai in pr['attributes'].items():
                if ai in done: continue
                A=acc[ai]
                if A['componentType']!=5126: continue
                base=name.split('_')[0]
                k=KBITS.get(base)
                if k is None: continue
                if base=='POSITION' and posbits is not None: k=posbits
                V=bv[A['bufferView']]; n=A['count']*{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[A['type']]
                off=V.get('byteOffset',0)+A.get('byteOffset',0)
                assert 'byteStride' not in V
                arr=np.frombuffer(b,dtype=np.float32,count=n,offset=off).copy()
                if base=='POSITION':
                    import math
                    mx=float(np.abs(arr).max()) or 1.0
                    e=math.floor(math.log2(mx))
                    k=max(0,min(k,int(23-e-11.7)))   # keep absolute step <= ~0.3 mm
                new=trunc(arr,k) if k>0 else arr
                b[off:off+n*4]=new.tobytes()
                if base=='POSITION':
                    v=new.reshape(-1,3); A['min']=[float(x) for x in v.min(0)]; A['max']=[float(x) for x in v.max(0)]
                done.add(ai)
    # relayout (re-encode images if asked)
    img_views={im['bufferView']:i for i,im in enumerate(j.get('images',[])) if 'bufferView' in im}
    nb=bytearray()
    for i,V in enumerate(bv):
        o=V.get('byteOffset',0); raw=bytes(b[o:o+V['byteLength']])
        if i in img_views and jpegq:
            im=Image.open(io.BytesIO(raw))
            if im.format=='JPEG':
                bio=io.BytesIO(); q=jpegq(im.size) if callable(jpegq) else jpegq
                im.convert('RGB').save(bio,'JPEG',quality=q,optimize=True,progressive=True,subsampling=2 if True else 0)
                if len(bio.getvalue())<len(raw): raw=bio.getvalue()
        while len(nb)%4: nb.append(0)
        V['byteOffset']=len(nb); V['byteLength']=len(raw); nb+=raw
    while len(nb)%4: nb.append(0)
    j['buffers'][0]['byteLength']=len(nb)
    js=json.dumps(j,separators=(',',':')).encode()
    while len(js)%4: js+=b' '
    total=12+8+len(js)+8+len(nb)
    out_b=struct.pack('<III',0x46546C67,2,total)+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(nb),0x004E4942)+bytes(nb)
    os.makedirs(os.path.dirname(out),exist_ok=True); open(out,'wb').write(out_b)
    return len(d),len(out_b)
if __name__=='__main__':
    src,dst=sys.argv[1],sys.argv[2]
    t0=t1=0
    for p in sorted(glob.glob(src+'/**/*.glb',recursive=True)):
        a,bb=process(p,os.path.join(dst,os.path.relpath(p,src))); t0+=a;t1+=bb
    print(t0,'->',t1)
