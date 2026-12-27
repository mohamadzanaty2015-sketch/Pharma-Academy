"""يولّد مجسمات 3D (ray marching) كصور PNG شفافة: python render3d.py"""
import numpy as np
from PIL import Image

TEAL,GOLD,WHITE,DARK,RED,GREEN=[np.array(c)/255 for c in
 [(22,160,148),(245,185,70),(235,242,245),(14,40,52),(210,75,68),(50,170,100)]]

def ln(v): return np.linalg.norm(v,axis=-1)
def sphere(c,r): return lambda p: ln(p-c)-r
def box(c,s,r=.1):
    def f(p):
        q=np.abs(p-c)-np.array(s)+r
        return ln(np.maximum(q,0))+np.minimum(q.max(-1),0)-r
    return f
def cap(a,b,r):
    a,b=np.array(a,float),np.array(b,float)
    def f(p):
        h=np.clip((p-a)@(b-a)/((b-a)@(b-a)),0,1)
        return ln(p-a-h[...,None]*(b-a))-r
    return f

def render(name,parts,size=384):
    g=np.linspace(-1.6,1.6,size*2)
    x,y=np.meshgrid(g,-g)
    ro=np.stack([x,y,np.full_like(x,4)],-1).reshape(-1,3)
    a,b=.38,.18  # دوران الكاميرا
    R=np.array([[np.cos(a),0,np.sin(a)],[0,1,0],[-np.sin(a),0,np.cos(a)]])@\
      np.array([[1,0,0],[0,np.cos(b),-np.sin(b)],[0,np.sin(b),np.cos(b)]])
    ro=ro@R.T; rd=R@np.array([0,0,-1.])
    dist=lambda p: np.min([f(p) for f,_ in parts],axis=0)
    t=np.zeros(len(ro)); live=np.arange(len(ro)); hit=np.zeros(len(ro),bool)
    for _ in range(90):
        d=dist(ro[live]+rd*t[live,None]); t[live]+=d
        hit[live[d<.004]]=True
        live=live[(d>=.004)&(t[live]<8)]
    p=(ro+rd*t[:,None])[hit]; e=.003
    n=np.stack([dist(p+o)-dist(p-o) for o in np.eye(3)*e],-1); n/=ln(n)[:,None]
    col=np.array([c for _,c in parts])[np.argmin([f(p) for f,_ in parts],axis=0)]
    L=R@np.array([-.5,.7,.6]); L/=ln(L)
    diff=np.clip(n@L,0,1); H=L-rd; H/=ln(H)
    spec=np.clip(n@H,0,1)**40; rim=(1-np.clip(n@-rd,0,1))**3
    rgba=np.zeros((len(ro),4))
    rgba[hit,:3]=col*(.35+.7*diff[:,None])+.5*spec[:,None]+.25*rim[:,None]
    rgba[hit,3]=1
    img=(np.clip(rgba,0,1)*255).astype(np.uint8).reshape(size*2,size*2,4)
    Image.fromarray(img).resize((size,size),Image.LANCZOS).save(f"assets/{name}.png")

def robot(sad):
    eye=RED if sad else TEAL; k=-.1 if sad else .1
    return [(box((0,.35,0),(.75,.55,.5),.3),WHITE),(box((0,.35,.42),(.58,.4,.12),.1),DARK),
     (sphere((-.24,.45,.57),.11),eye),(sphere((.24,.45,.57),.11),eye),
     (cap((-.2,.18+k,.58),(0,.18,.58),.035),eye),(cap((0,.18,.58),(.2,.18+k,.58),.035),eye),
     (cap((0,.9,0),(0,1.2,0),.04),GOLD),(sphere((0,1.28,0),.13),GOLD),
     (sphere((-.8,.35,0),.18),GOLD),(sphere((.8,.35,0),.18),GOLD),
     (box((0,-.65,0),(.5,.4,.35),.2),TEAL),(box((0,-.6,.34),(.07,.2,.05),.02),WHITE),
     (box((0,-.6,.34),(.2,.07,.05),.02),WHITE),
     (cap((-.6,-.45,0),(-.95,-.85,.15),.12),WHITE),(cap((.6,-.45,0),(.95,-.1,.2),.12),WHITE)]

MODELS={
 "happy":robot(False), "sad":robot(True),
 "stage0":[(box((0,-.1,0),(.95,.75,.6),.15),TEAL),(box((0,.8,0),(.4,.2,.15),.1),GOLD),
   (box((0,-.1,.62),(.14,.45,.08),.04),WHITE),(box((0,-.1,.62),(.45,.14,.08),.04),WHITE)],
 "stage1":[(cap((-.65,-.65,0),(0,0,0),.45),TEAL),(cap((0,0,0),(.65,.65,0),.44),WHITE)],
 "stage2":[(box((0,.25,0),(.85,.7,.22),.2),GREEN),(cap((0,-.35,0),(0,-.75,0),.34),GREEN),
   (cap((-.35,.25,.3),(-.08,0,.3),.12),WHITE),(cap((-.08,0,.3),(.42,.55,.3),.12),WHITE)],
 "stage3":[(cap((-.35,-.5,0),(.35,-.5,0),.55),GOLD),(sphere((0,.25,0),.5),GOLD),
   (sphere((0,.95,0),.28),TEAL),(box((0,-.4,.55),(.25,.25,.08),.05),WHITE)],
 "stage4":[(box((0,.15,0),(.9,.45,.5),.12),TEAL),(cap((-.9,.6,0),(-1.2,.95,0),.08),GOLD),
   (sphere((-.55,-.65,.3),.22),DARK),(sphere((.55,-.65,.3),.22),DARK),
   (box((-.3,.75,0),(.25,.3,.2),.08),WHITE),(box((.35,.7,0),(.2,.22,.2),.08),GOLD)],
}

if __name__=="__main__":
    for name,parts in MODELS.items(): render(name,parts)
