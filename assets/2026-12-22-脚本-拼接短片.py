# join rendered frames into one zoom: in-between frames are made by enlarging the previous frame and cross-fading to the next
import glob,re,sys,math,subprocess,os
from PIL import Image,ImageDraw,ImageFont
W,H=960,540; PER=16
ST=[('A',147.969,1.5),('B',1.5,2.5e-3),('C',2.5e-3,6e-5),('D',6e-5,1.2e-6),('E',1.2e-6,1.2e-8),('F',1.2e-8,4.5e-10)]
key={}
for s,w0,w1 in ST:
    L=[]
    for f in sorted(glob.glob(f'fr/{s}_*.png')):
        i=int(re.findall(r'_(\d+)',f)[0]); i=i if s=='A' else i-5
        L.append((w0*10**(-i/PER),f))
    key[s]=sorted(L,reverse=True)
cache={}
def im(f):
    if f not in cache: cache[f]=Image.open(f).convert('RGB').resize((W,H),Image.LANCZOS)
    return cache[f]
def zoomed(f,k):                       # k>=1: enlarge about the centre
    m=im(f); a,b=W/k,H/k; return m.resize((W,H),Image.BICUBIC,box=((W-a)/2,(H-b)/2,(W+a)/2,(H+b)/2)) if k>1.0005 else m
from PIL import ImageFilter
M={}
def feather(z):                        # soft edge so the pasted frame leaves no visible border
    if z not in M:
        q=Image.new('L',z,0); b=max(6,z[1]//14); q.paste(255,(b,b,z[0]-b,z[1]-b)); M[z]=q.filter(ImageFilter.GaussianBlur(b*.45))
    return M[z]
def stage(s,w):
    L=key[s]; a=[x for x in L if x[0]>=w*.9999]; b=[x for x in L if x[0]<w*.9999]
    if not a: return None
    A=zoomed(a[-1][1],a[-1][0]/w)
    if not b: return A if a[-1][0]/w<1.6 else None
    t=math.log(a[-1][0]/w)/math.log(a[-1][0]/b[0][0])
    if t<.02: return A
    # the next frame shown slightly early must be shrunk: paste it in the middle of A
    k=b[0][0]/w; B=im(b[0][1]).resize((round(W*k),round(H*k)),Image.LANCZOS); C=A.copy(); C.paste(B,((W-B.width)//2,(H-B.height)//2),feather(B.size))
    return Image.blend(A,C,min(1,max(0,t)))
F=ImageFont.truetype('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc',24)
U=[(1,'米'),(1e-2,'厘米'),(1e-3,'毫米'),(1e-6,'微米'),(1e-9,'纳米')]
def bar(m,w):
    d=ImageDraw.Draw(m); goal=w*.2; e=math.floor(math.log10(goal)); v=max(x*10**e for x in(.5,1,2,5) if x*10**e<=goal*1.001); px=W*v/w
    u=next(((q,n) for q,n in U if v>=q*.999),U[-1]); t=f'{v/u[0]:.3g} {u[1]}'
    for o,c in((1,(0,0,0)),(0,(255,255,255))): d.line([(40+o,H-66+o),(40+px+o,H-66+o)],fill=c,width=2); d.text((40+o,H-56+o),t,font=F,fill=c)
    return m
fps=24; SEC=float(sys.argv[1]) if len(sys.argv)>1 else 14; n=int(SEC*fps); a,b=math.log(140),math.log(5e-10); os.makedirs('v',exist_ok=True)
for f in glob.glob('v/*'): os.remove(f)
for i in range(n):
    w=math.exp(a+(b-a)*i/(n-1)); s=[q for q in ST if q[1]>=w>q[2]][0]; j=ST.index(s); m=stage(s[0],w)
    if j+1<len(ST):                     # hand-over: next scene fades in before this one ends
        r=w/ST[j+1][1]
        if r<2:
            N=stage(ST[j+1][0],w)
            if N: m=Image.blend(m,N,1-math.log(r)/math.log(2))
    bar(m,w).save(f'v/{i:04d}.jpg',quality=93)
subprocess.run(['ffmpeg','-y','-loglevel','error','-framerate',str(fps),'-i','v/%04d.jpg','-c:v','libx264','-crf','25','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart','zoom.mp4'],check=True)
print(n,'frames',os.path.getsize('zoom.mp4'))
