"""Leo's three builds (mid, slim, fat) and resting poses (sit, loaf, roll), sculpted from the grain body.
make(P1, W, E, tt) -> {(build, pose): vertices}, {pose: joints}.  Leo faces -Y, Z is up."""
import numpy as np, math
HP=np.array([0,-.092,1.411]); FY,HY,LX=.019,.848,.111; C0=.98
TJ=np.array([[0,1.042,1.075],[0,1.23,1.095],[0,1.414,1.268],[0,1.478,1.558],[0,1.423,1.854],[0,1.54,2.13]])
def ss(x): x=np.clip(x,0,1); return x*x*(3-2*x)
def bump(y,a,b,s): return ss((y-a)/s+.5)*ss((b-y)/s+.5)
def rot(rx=0,ry=0,rz=0):
    cx,sx,cy,sy,cz,sz=[f(math.radians(a)) for a in(rx,ry,rz) for f in(math.cos,math.sin)]
    return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
def between(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c+1e-9)
def along(pts):                                                  # tail joints on a drawn path, at the tail's own lengths
    p=np.array(pts,float); t=np.linspace(0,len(p)-1,400); i=np.clip(t.astype(int),0,len(p)-2); u=(t-i)[:,None]; g=lambda k:p[np.clip(i+k,0,len(p)-1)]
    q=.5*(2*g(0)+(g(1)-g(-1))*u+(2*g(-1)-5*g(0)+4*g(1)-g(2))*u**2+(3*g(0)-g(-1)-3*g(1)+g(2))*u**3); d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
    L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(TJ,axis=0),axis=1))]; L*=min(1,d[-1]/L[-1]); return np.c_[[np.interp(L,d,q[:,k]) for k in range(3)]].T
def spline(J,u):                                                  # smooth line through the joints, straight on past both ends
    def at(u): i=np.clip(np.floor(u).astype(int),0,4); f=np.clip(u-i,0,1)[:,None]; g=lambda k:J[np.clip(i+k,0,5)]; return .5*(2*g(0)+(g(1)-g(-1))*f+(2*g(-1)-5*g(0)+4*g(1)-g(2))*f**2+(3*g(0)-g(-1)-3*g(1)+g(2))*f**3)
    v=np.clip(u,0,5); t=at(np.minimum(v+.06,5))-at(np.maximum(v-.06,0)); t/=np.linalg.norm(t,axis=1,keepdims=True); return at(v),t
class Pose:
    def __init__(s,head,hr,tail,yaw=-55): s.yaw=rot(0,0,yaw); s.head=np.array(head,float); s.hr=rot(*hr); s.tail=along(tail)
POSES={
 'sit':Pose((0,.02,1.40),(3,0,0),[(0,.60,.16),(.12,.72,.07),(.30,.66,.06),(.40,.44,.06),(.38,.16,.06),(.24,-.08,.06),(.04,-.17,.06)]),
 'loaf':Pose((0,.02,.70),(3,0,0),[(0,.86,.26),(.16,.98,.10),(.40,.88,.065),(.53,.60,.065),(.54,.26,.065),(.44,-.06,.065),(.20,-.27,.065)]),
 'roll':Pose((-.10,-.05,.365),(5,-13,4),[(.40,.06,.19),(.47,-.14,.11),(.32,-.32,.07),(.02,-.375,.07),(-.32,-.33,.07),(-.60,-.13,.07),(-.71,.10,.07)],-150)}
def build(P,W,kind):
    o=P.copy(); x,y,z=P.T; legs=sum(v for k,v in W.items() if k.startswith(('hind','front'))); b=W['body']; fat=kind=='fat'; mid=kind=='mid'
    g=bump(y,-.18,1.02,.34); dz=z-C0
    kx=1+(1.0 if fat else .30 if mid else -.17)*g; kz=1+((.05*(dz>0)+.32*(dz<0)) if mid else (.16*(dz>0)+1.05*(dz<0)) if fat else (-.03-.20*(dz<0)*bump(y,.25,.8,.3)))*g
    o[:,0]+=b*x*(kx-1); o[:,2]+=b*dz*(kz-1)
    for k in('hindL','hindR','frontL','frontR'):
        lx=LX*(1 if k[-1]=='L' else -1); ly=HY if k[0]=='h' else FY; w=W[k+'_up']+W[k+'_low']+W[k+'_paw']*ss((z-.03)/.12); kk=(1.30 if fat else 1.08 if mid else .86); up=(1+.30*W[k+'_up'] if fat else 1); o[:,0]+=w*((x-lx)*(kk*up-1)+(lx*.22 if fat else 0)); o[:,1]+=w*(y-ly)*(kk*up-1)
        if fat: o[:,0]+=W[k+'_paw']*(1-ss((z-.03)/.12))*lx*.22
    c=W['head']*ss((1.52-z)/.22)*ss((np.abs(x)-.10)/.14); o[:,0]*=1+(.13 if fat else .04 if mid else -.05)*c
    return o
def curve(y,knots):                                              # spine: knots = (rest y, pitch) -> centre (y,z) and pitch
    ks=np.array(knots); g=np.linspace(-.7,1.3,801); th=np.radians(np.interp(g,ks[:,0],ks[:,1])); k=np.ones(25)/25; th=np.convolve(np.pad(th,12,'edge'),k,'valid'); dy=np.cumsum(np.cos(th))*.0025; dz=-np.cumsum(np.sin(th))*.0025
    return np.interp(y,g,dy),np.interp(y,g,dz),np.interp(y,g,th)
def fair(Z,E,mask,it):
    n=len(Z); d=np.zeros(n); np.add.at(d,E.ravel(),1)
    for _ in range(it):
        for lam in(.6,-.52): a=np.zeros_like(Z); np.add.at(a,E[:,0],Z[E[:,1]]); np.add.at(a,E[:,1],Z[E[:,0]]); Z=Z+lam*mask[:,None]*(a/d[:,None]-Z)
    return Z
def soft(Z,E,mask,it):
    n=len(Z); d=np.zeros(n); np.add.at(d,E.ravel(),1)
    for _ in range(it): a=np.zeros_like(Z); np.add.at(a,E[:,0],Z[E[:,1]]); np.add.at(a,E[:,1],Z[E[:,0]]); Z=Z+.6*mask[:,None]*(a/d[:,None]-Z)
    return Z
def bones(name):                                                 # name -> rotation, new origin, old origin
    p=POSES[name]; B={'head':(p.hr,p.head,HP)}
    for i in range(5): B[f'tail{i+1}']=(between(p.yaw@(TJ[i+1]-TJ[i]),p.tail[i+1]-p.tail[i])@p.yaw,p.tail[i],TJ[i])
    return B
ring=lambda y:np.radians(232)-(y+.12)/1.17*np.radians(252)
def pose(P,W,E,name,kind,tt):
    x,y,z=P.T; B=bones(name); wide={'fat':1,'mid':.25,'slim':-.3}[kind]; body=np.zeros_like(P); legs=np.zeros_like(P); dz=z-C0
    if name=='sit':
        cy,cz,th=curve(y,[(-.35,5),(-.05,22),(.12,46),(.40,68),(.78,62),(.92,34),(1.1,4)]); ay,az,_=curve(np.array([FY]),[(-.35,5),(-.05,22),(.12,46),(.40,68),(.78,62),(.92,34),(1.1,4)])
        hip=ss((y-.35)/.4); body=np.c_[x*(1+.38*hip),FY+.015+cy-ay+np.sin(th)*dz*(1+.12*hip),C0+.01+cz-az+np.cos(th)*dz*(1+.12*hip)]
    if name!='sit':                                              # lay the cross-section on a bread-shaped outline, flat underneath
        half=np.interp(y,[-.4,0,.5,.9,1.06],[.18,.20,.21,.20,.10])*{'fat':1.62,'mid':1.18,'slim':.84}[kind]; nx,nz=x/half,np.where(dz>0,dz/.23,dz/(.25*(1+.5*max(wide,0)))); r=np.clip(np.hypot(nx,nz),0,1); ph=np.arctan2(nz,nx); c,q_=np.cos(ph),np.sin(ph)
        X=r*np.where(q_>0,c,np.sign(c)*np.abs(c)**.45); Y=r*np.where(q_>0,q_,-np.abs(q_)**.55)
    if name=='loaf':
        f=np.clip((y-.36)/.74,-1.05,1.0); e=np.clip(1-np.abs(f)**3.2*.5,.1,1); A=.40+.18*wide; h=.26; H=.36+.10*wide
        body=np.c_[X*A*e,.30+(y-.36)*(.86+.06*max(wide,0)),h+np.where(Y>0,Y*H*e,Y*(h-.004))]
    if name=='roll':                                             # the spine runs round a ring, belly down
        a=ring(y); A=.33+.07*wide; h=.24; H=.34+.09*wide; e=1-.22*ss((y-.80)/.28); rr=.36-X*A*e
        body=np.c_[rr*np.cos(a),.29+rr*np.sin(a),h+np.where(Y>0,Y*H*e,Y*(h-.004))]
    Z=body*W['body'][:,None]
    for k in('hindL','hindR','frontL','frontR'):
        s=1 if k[-1]=='L' else -1; hind=k[0]=='h'; lx,ly=s*LX,(HY if hind else FY); w=W[k+'_up']+W[k+'_low']+W[k+'_paw']; dx,dy=x-lx,y-ly
        if name=='sit' and not hind: q=np.c_[x*(.92-.10*ss((.4-z)/.3)),y-.02*ss((.5-z)/.4),z]
        elif name=='sit':
            K=np.array([[0,.205,.13,0,0,0,1],[.15,.21,.17,.03,.01,0,1],[.22,.215,.22,.075,55,0,1.1],[.34,.215,.32,.11,74,0,1.25],[.50,.21,.40,.18,60,0,1.75],[.66,.185,.40,.28,36,0,1.7],[.80,.15,.42,.38,30,0,1.35],[1.0,.12,.44,.48,40,0,1.1]])
            c=lambda j:np.interp(z,K[:,0],K[:,j]); an=np.radians(c(4)); sc=c(6); q=np.c_[s*(c(1)+.05*max(wide,0))+dx*sc,c(2)+dy*sc*np.cos(an)+0*z,c(3)-0*z+dy*sc*np.sin(an)*-1]; low=ss((.20-z)/.10); q=q*(1-low)[:,None]+np.c_[s*(.205+.05*max(wide,0))+dx,.14+dy,z]*low[:,None]
        else:                                                    # folded away under the body
            u=np.c_[lx*.75+dx*.6,ly+dy*.55,np.zeros(len(P))]
            if name=='loaf': q=np.c_[u[:,0],.30+(u[:,1]-.36)*.72,.004+z*.02]
            else: a=ring(u[:,1]); rr=.36-u[:,0]*.7; q=np.c_[rr*np.cos(a),.29+rr*np.sin(a),.004+z*.02]
        Z+=q*w[:,None]
    R_,o1,o0=B['head']; Z+=((P-o0)@R_.T+o1)*W['head'][:,None]; wt=sum(W[f'tail{i}'] for i in range(1,6))
    u=(tt-.08)/.92*5; c0,t0=spline(TJ,u); c1,t1=spline(POSES[name].tail,u); yw=POSES[name].yaw; Z[wt>0]+=(np.array([between(yw@a,b)@yw@v for a,b,v in zip(t0[wt>0],t1[wt>0],(P-c0)[wt>0])])*(1+.18*max(wide,0))+c1[wt>0])*wt[wt>0,None]
    paw=sum(W[k+'_paw'] for k in('hindL','hindR','frontL','frontR')) if name=='sit' else 0
    m=1-ss((W['head']-(.8 if name=='roll' else .55))/(.2 if name=='roll' else .4)); tl=sum(W[f'tail{i}'] for i in range(1,6)); m=m*(1-ss((tl-(.35 if name=='sit' else .75))/(.5 if name=='sit' else .25)))*(1-ss((paw-.3)/.5) if name=='sit' else 1)
    Z=soft(Z,E,m*(1 if name=='sit' else .5+.5*ss((z-1.06)/.12)*ss((.35-y)/.2)),{'sit':14,'loaf':18,'roll':30}[name]); Z[:,2]=np.maximum(Z[:,2],.004+.02*np.clip(z*.1,0,1)); return Z
def make(P1,W,E,tt):
    out={}
    for kind in('mid','slim','fat'):
        b=build(P1,W,kind); 
        b=P1+soft(b-P1,E,(1-ss((W['head']-.8)/.2))*W['body'],4)
        out[kind,'stand']=b
        for n in POSES: out[kind,n]=pose(b,W,E,n,kind,tt)
    return out
