"""Leo walking, frame numbers instead of angles (of FR frames). VIEW=turn in degrees. blender -b --factory-startup -P leo3d_walk.py -- OUTDIR SIZE SAMPLES HAIRS ANGLE [ANGLE ...]   (angles in degrees; SAVE=path.blend also saves the scene)"""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; OUT,SIZE,SAMP,HAIRS=a[0],int(a[1]),int(a[2]),int(a[3]); ANG=[float(x) for x in a[4:]]
rng=np.random.default_rng(5); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def lin(h): c=np.array([int(h[i:i+2],16) for i in(0,2,4)])/255.; return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
# ---------- shape: a smooth union of simple solids on a grid ----------
VX=.0125; lo=np.array([-.72,-.80,-.06]); hi=np.array([.72,1.50,2.10]); n=((hi-lo)/VX).astype(int)
X,Y,Z=np.meshgrid(*[(lo[i]+VX*np.arange(n[i])).astype(np.float32) for i in range(3)],indexing='ij')
def ell(P,c,r):
    p=[(P[i]-c[i])/r[i] for i in range(3)]; k0=np.sqrt(p[0]**2+p[1]**2+p[2]**2); k1=np.sqrt(sum((p[i]/r[i])**2 for i in range(3)))+1e-6; return k0*(k0-1)/k1
def cap(P,a,b,ra,rb):
    a=np.array(a,float);b=np.array(b,float); d=b-a; t=np.clip(sum((P[i]-a[i])*d[i] for i in range(3))/d.dot(d),0,1); return np.sqrt(sum((P[i]-a[i]-d[i]*t)**2 for i in range(3)))-(ra+(rb-ra)*t)
def un(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1); return b*(1-h)+a*h-k*h*(1-h)
HD=.24; P=(X,Y,Z); AX=(np.abs(X),Y,Z); HPt=(X,Y,Z+HD); HA=(np.abs(X),Y,Z+HD)
def catmull(p,m=14):
    p=[np.array(q,float) for q in p]; p=[2*p[0]-p[1]]+p+[2*p[-1]-p[-2]]; o=[]
    for i in range(1,len(p)-2):
        for k in range(m): t=k/m; o.append(.5*(2*p[i]+(p[i+1]-p[i-1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t*t+(3*p[i]-p[i-1]-3*p[i+1]+p[i+2])*t**3))
    return np.array(o+[p[-2]])
TAIL=catmull([(0,.90,.78),(0,1.04,.82),(0,1.18,.94),(0,1.25,1.12),(0,1.21,1.32),(0,1.25,1.52)])
def taild(P):
    d=None;T=None
    for i in range(len(TAIL)-1):
        q=TAIL[i];w=TAIL[i+1]-q; t=np.clip(sum((P[k]-q[k])*w[k] for k in range(3))/w.dot(w),0,1); e=np.sqrt(sum((P[k]-q[k]-w[k]*t)**2 for k in range(3))); u=(i+t)/(len(TAIL)-1)
        if d is None:d,T=e,u
        else: m=e<d; d=np.where(m,e,d);T=np.where(m,u,T)
    return d-(.078+.016*np.sin(T*3)),T
def ear(P,front=0,s=1.):
    b=np.array([.275,-.06,1.60]); t=np.array([.47,-.07,2.19]); up=(t-b); L=np.linalg.norm(up); up/=L; rt=np.array([up[2],0,-up[0]]); f=np.cross(up,rt); f=np.array([.18,-.98,0]) ; f/=np.linalg.norm(f)
    q=[P[i]-b[i] for i in range(3)]; v=sum(q[i]*up[i] for i in range(3))/L; u=sum(q[i]*rt[i] for i in range(3)); w=sum(q[i]*f[i] for i in range(3)); V=np.clip(v,-.2,1)
    hw=(.205*(1-V)**.80+.010)*s; hd=(.105*(1-V)**.7+.012)*s; e=(np.sqrt((u/hw)**2+((w-front)/hd)**2)-1)*np.minimum(hw,hd); return np.maximum(e,(v-1)*L),u,v,w
body=cap(P,(0,.10,.69),(0,.74,.685),.245,.262)
body=un(body,ell(P,(0,.02,.71),(.235,.21,.26)),.08); body=un(body,ell(AX,(.150,.76,.58),(.150,.215,.25)),.06); body=un(body,ell(P,(0,.0,.90),(.20,.20,.20)),.10)
LEGS=[(sx*.150,y0,yf) for sx in(-1,1) for y0,yf in((.06,-.025),(.80,.715))]
for y0,yf in((.06,-.025),(.80,.715)):
    body=un(body,un(cap(AX,(.150,y0,.56),(.150,y0,.10),.112,.088),ell(AX,(.150,yf,.076),(.102,.135,.080)),.05),.05)
td,_=taild(P); body=un(body,td,.05)
head=un(ell(HPt,(0,-.13,1.47),(.462,.385,.352)),ell(HA,(.20,-.20,1.36),(.262,.255,.215)),.10)
head=un(head,ell(HA,(.075,-.475,1.295),(.115,.105,.092)),.055)
e1,_,_,_=ear(HA); e2,_,v2,_=ear(HA,.088,.80); eard=np.maximum(e1,-e2); eard=np.where(v2<.0,e1,eard); eard=np.maximum(eard,-(v2+.22)*.59); head=un(head,eard,.10)
F=np.maximum(un(body,head,.03),-(Z-.004)); del X,Y,Z
import openvdb
g=openvdb.FloatGrid(1.0); g.copyFromArray(np.clip(F,-.05,.05).astype(np.float32),tolerance=0); pts,quads=g.convertToQuads(isovalue=0)
V=pts*VX+lo; me=bpy.data.meshes.new('leo'); me.from_pydata(V.tolist(),[],quads[:,::-1].tolist()); me.validate(); me.update()
Leo=bpy.data.objects.new('leo',me); piv=bpy.data.objects.new('turn',None); sc.collection.objects.link(piv); sc.collection.objects.link(Leo); Leo.parent=piv; piv.location=(0,.40,0)
Leo.location=(0,-.40,0)
sm=Leo.modifiers.new('s','SMOOTH'); sm.factor=.5; sm.iterations=4
for p in me.polygons:p.use_smooth=True
bpy.context.view_layer.update(); ev=Leo.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
nv=len(ev.vertices); co=np.empty(nv*3);ev.vertices.foreach_get('co',co);co=co.reshape(-1,3); no=np.empty(nv*3);ev.vertices.foreach_get('normal',no);no=no.reshape(-1,3)
me.vertices.foreach_set('co',co.ravel()); Leo.modifiers.clear(); me.update(); c0=np.array([0,.3,.7])

if (no*(co-c0)).sum()<0: no=-no; me.flip_normals()
# ---------- colours, the same markings as the drawing ----------
OR,OR2,DK,CR,PK,BL=[lin(h) for h in('ee9136','f8b058','c96a26','fff3de','f0a898','f29868')]
def wob(p,s,f): return s*(np.sin(p[:,0]*f+1.3)*np.sin(p[:,1]*f*1.1+.4)+np.sin(p[:,2]*f*.9+2.1)*np.cos(p[:,0]*f*1.3))*.5
def paint(p,nr):
    """marking (0 orange, 1 dark stripe, 2 cream, 3 pink, 4 blush) for each point"""
    x,y,z=p.T; hd=(z>.93)&(y<.30); zb=z; z=np.where(hd,z+HD,z); ax=np.abs(x); m=np.zeros(len(p),int); w=wob(p,.012,23)
    T,tt=taild((x,y,zb)); tl=(T<.03)&(y>.9)&(tt>.10); E,u,v,ww=ear((ax,y,z)); er=(E<.03)&(v>.20)&(z>1.70)
    bd=~hd&~tl
    # back and sides
    for h,q in((.26,.034),(.43,.038),(.60,.038),(.77,.034)): m[bd&(z>.55)&(np.abs(y-h+.10*(z-.9)+w*.8)<q*np.clip((z-.60)/.22,0,1)**.6)]=1
    for h,y0 in((.43,.06),(.34,.06),(.52,.80),(.42,.80),(.32,.80)): m[bd&(z<.60)&(ax>.15)&(np.abs(z-h+w*.6)<.021*np.clip((ax-.15)/.06,0,1))&(np.abs(y-y0)<.2)]=1
    m[bd&(nr[:,1]<-.15)&(y<.0)&(z>.50)&(ax+w<.21*np.clip((z-.48)/.25,0,1)**.7)]=2; m[bd&(nr[:,2]<-.62)&(z>.40)&(z<.60)&(ax+w<.13)&(y<.78)]=2
    m[bd&(z+w*1.2<.195)]=2
    # tail
    for b0,b1 in((.30,.37),(.45,.52),(.60,.67),(.74,.80)): m[tl&(tt+w*.5>b0)&(tt+w*.5<b1)]=1
    m[tl&(tt+w*.6>.865)]=2
    # head
    for c,z0,s in((0,1.575,.030),(.115,1.60,.027),(.225,1.635,.024)):
        k=np.clip((z-z0)/.10,0,1)*np.clip((z-1.45)/.1+np.clip(.35-y,0,1)*0,0,1); cc=c*(1+.55*np.clip(z-1.6,0,1)) if c else 0; m[hd&~er&(np.abs(ax-cc+w*.5)<s*k)&(z>z0)]=1
    for h in(1.545,1.43): m[hd&~er&(ax>.27)&(z<1.70)&(np.abs(z-h-.28*(ax-.36)+w*.5)<.026*np.clip((ax-.27)/.10,0,1)*np.clip((.22-y)/.15,0,1))]=1
    for h in(1.62,1.46,1.31): m[hd&~er&(y>.02)&(ax<.30)&(np.abs(z-h+.25*ax+w*.5)<.028*np.clip((.30-ax)/.12,0,1)*np.clip((y-.02)/.08,0,1))]=1
    mz=((x/.265)**2+((z-1.275)/.135)**2<1+w*4)|((ax<.052)&(z<1.42)&(z>1.27)); m[hd&(y<-.20)&mz]=2; m[hd&(z<1.25)&(y<-.12)&(ax<.24)]=2
    m[hd&(m==0)&(y<-.2)&((ax-.315)**2+((z-1.335)*1.35)**2<.062**2)]=4
    m[er&(ww>.0)&(np.abs(u)<.152*(1-np.clip(v,0,1))**.8+.0)&(v<.88)&(nr[:,1]<.35)]=3; m[er&(ww<=.045)&(m!=3)&((np.abs(v-.62)<.035)|(np.abs(v-.40)<.04))&(u<-.03)]=1
    return m
CT=np.array([OR,DK,CR,PK,BL])
def colour(p,m):
    c=CT[m].copy(); k=np.clip(.5+wob(p,1,7)*.9,0,1)[:,None]; o=m==0; c[o]=(OR*(1-k)+OR2*k)[o]; b=m==4; c[b]=c[b]*.55+OR2*.45; return c
vc=colour(co,paint(co,no)); at=me.color_attributes.new('col','FLOAT_COLOR','POINT'); at.data.foreach_set('color',np.c_[vc,np.ones(nv)].ravel())
def mat(name,rough=.9,attr=None,hexc=None,sheen=0,coat=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; p=m.node_tree.nodes['Principled BSDF']; p.inputs['Roughness'].default_value=rough; p.inputs['Sheen Weight'].default_value=sheen; p.inputs['Coat Weight'].default_value=coat; p.inputs['Specular IOR Level'].default_value=.5 if coat else .12
    if attr: q=m.node_tree.nodes.new('ShaderNodeAttribute'); q.attribute_name=attr; m.node_tree.links.new(q.outputs['Color'],p.inputs['Base Color'])
    else: p.inputs['Base Color'].default_value=(*lin(hexc),1)
    return m
me.materials.append(mat('felt',.95,'col'))
# ---------- short soft fur ----------
ev.calc_loop_triangles(); nt=len(ev.loop_triangles); tr=np.empty(nt*3,int); ev.loop_triangles.foreach_get('vertices',tr); tr=tr.reshape(-1,3); A,B,C=co[tr[:,0]],co[tr[:,1]],co[tr[:,2]]
ar=np.linalg.norm(np.cross(B-A,C-A),axis=1); t=rng.choice(nt,HAIRS,p=ar/ar.sum()); r1,r2=np.sqrt(rng.random(HAIRS)),rng.random(HAIRS); w0,w1,w2=1-r1,r1*(1-r2),r1*r2
bp=A[t]*w0[:,None]+B[t]*w1[:,None]+C[t]*w2[:,None]; bn=no[tr[t,0]]*w0[:,None]+no[tr[t,1]]*w1[:,None]+no[tr[t,2]]*w2[:,None]; bn/=np.linalg.norm(bn,axis=1,keepdims=True)+1e-9
EYE,EZ,NZ=.180,1.435-HD,1.352-HD
def hit(x,z): 
    ok,l,nn,_=Leo.ray_cast(Vector((x,-3,z)),Vector((0,1,0))); return l,nn
bpy.context.view_layer.update(); eL,eN=hit(-EYE,EZ); eR,eM=hit(EYE,EZ); nL,nN=hit(0,NZ)
ok=bp[:,2]>.012
for l,r in((eL,.046),(eR,.046),(nL,.045)): ok&=np.linalg.norm((bp-np.array(l))*[1,.6,1],axis=1)>r
bp,bn=bp[ok],bn[ok]; N=len(bp); mk=paint(bp,bn); cl=colour(bp,mk)*rng.normal(1,.10,(N,1)).clip(.7,1.3)
hd=(bp[:,2]>.95)&(bp[:,1]<.30); lg=np.clip((.56-bp[:,2])/.12,0,1)[:,None]; fl=np.where(hd[:,None],np.c_[bp[:,0]*1.3,(bp[:,1]+.5)*.9,(bp[:,2]-1.36+HD)*.6],np.c_[bp[:,0]*.3,np.full(N,.95),np.full(N,-.30)]*(1-lg)+np.array([0,.1,-1.])*lg)
_,ev_,vv,_=ear((np.abs(bp[:,0]),bp[:,1],bp[:,2]+HD)); isear=hd&(vv>.2)&(bp[:,2]>1.72-HD); fl[isear]=[0,0,1]; T,tt=taild(bp.T); tl=(T<.03)&(tt>.10)&(bp[:,1]>.9); ti=(np.clip(tt*(len(TAIL)-1),0,len(TAIL)-2)).astype(int); fl[tl]=(TAIL[ti+1]-TAIL[ti])[tl]
fl-=bn*(fl*bn).sum(1,keepdims=True); fl/=np.linalg.norm(fl,axis=1,keepdims=True)+1e-6
ln=np.full(N,.036); ln[isear]=.022; ln[(mk==2)&~hd&(bp[:,2]>.4)]=.046; ln[hd&(np.abs(bp[:,0])>.36)&(bp[:,2]<1.5-HD)]=.050; ln[bp[:,2]<.2]=.024; ln[tl]=.044; ln[hd&(bp[:,1]<-.36)]=.024
ln*=rng.uniform(.6,1.25,N); jit=rng.normal(0,.28,(N,3)); d=bn*.62+fl*.70+jit; d/=np.linalg.norm(d,axis=1,keepdims=True); K=4
hp=np.stack([bp-bn*.004+d*ln[:,None]*s+(fl*.35-bn*.25)*ln[:,None]*s*s for s in np.linspace(0,1,K)],1)
def hairs(name,pts,cols,rad,m):
    n,k,_=pts.shape; hc=bpy.data.hair_curves.new(name); hc.add_curves([k]*n); hc.position_data.foreach_set('vector',pts.astype(np.float32).ravel())
    r=hc.attributes.new('radius','FLOAT','POINT') if 'radius' not in hc.attributes else hc.attributes['radius']; r.data.foreach_set('value',np.tile(rad*np.linspace(1,.25,k),n).astype(np.float32))
    c=hc.attributes.new('col','FLOAT_COLOR','CURVE'); c.data.foreach_set('color',np.c_[cols,np.ones(n)].astype(np.float32).ravel()); hc.materials.append(m); o=bpy.data.objects.new(name,hc); sc.collection.objects.link(o); o.parent=Leo; return o
FUR=hairs('fur',hp,cl.clip(0,1),.0027,mat('fur',.9,'col',sheen=.0))
# inner ear tufts
q=[]
for s in(-1,1):
    for k in range(150):
        b=np.array([s*(.245+rng.uniform(-.05,.06)),-.155+rng.uniform(-.03,.02),1.70-HD+rng.uniform(-.02,.05)]); e=b+np.array([s*(.055+rng.uniform(-.06,.09)),rng.uniform(-.01,.05),rng.uniform(.07,.20)]); q.append([b+(e-b)*t+np.array([0,-.03*math.sin(t*2.6),0]) for t in np.linspace(0,1,6)])
TUFTP=np.array(q); TUFT=hairs('eartuft',TUFTP,np.tile(CR,(len(q),1))*rng.uniform(.85,1.05,(len(q),1)),.0042,bpy.data.materials['fur'])
# ---------- bean eyes, nose, whiskers ----------
def ball(name,loc,nrm,r,m,fn=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48,ring_count=24,radius=1); o=bpy.context.object; o.name=name; o.data.materials.append(m)
    for v in o.data.vertices:
        if fn: v.co=fn(v.co)
        v.co=Vector((v.co.x*r[0],v.co.y*r[1],v.co.z*r[2]))
    for p in o.data.polygons:p.use_smooth=True
    o.rotation_euler=Vector(nrm).to_track_quat('-Y','Z').to_euler(); o.location=loc; o.parent=Leo; return o
bk=mat('bean',.28,None,'1b100c',coat=.35)
for l,nn in((eL,eN),(eR,eM)): ball('eye',l+nn*.006,nn,(.036,.022,.043),bk)
ball('nose',nL+nN*.004,Vector((0,-1,.12)),(.047,.030,.032),mat('nose',.55,None,'df7466',coat=.1),lambda c:Vector((c.x*(1 if c.z>0 else 1-.55*(-c.z)**1.2),c.y,c.z)))
wm=mat('whisk',.6,None,'fff6e6'); 
for s in(-1,1):
    for z,dz,L in((1.30,.05,.42),(1.275,-.03,.44),(1.25,-.12,.40)):
        b,_n=hit(s*.135,z-HD); c=bpy.data.curves.new('w','CURVE'); c.dimensions='3D'; c.bevel_depth=.0034; sp=c.splines.new('POLY'); sp.points.add(12)
        for i,p in enumerate(sp.points): t=i/12; p.co=(b.x+s*L*t,b.y+.16*t,b.z+dz*t-.05*t*t,1); p.radius=1-.8*t
        o=bpy.data.objects.new('w',c); c.materials.append(wm); sc.collection.objects.link(o); o.parent=Leo
# ---------- light, floor, camera ----------
bpy.ops.mesh.primitive_plane_add(size=30); fpl=bpy.context.object; fpl.is_shadow_catcher=True
def lamp(kind,loc,p,h,size,tgt=(0,0,1)):
    l=bpy.data.lights.new('l',kind); l.energy=p; l.color=lin(h); l.size=size; o=bpy.data.objects.new('l',l); o.location=loc; o.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
lamp('AREA',(-3.2,-4.2,4.6),330,'fff0dc',2.6); lamp('AREA',(4,-3,2.2),75,'dfe8ff',3.5); lamp('AREA',(1.5,4,4),240,'ffe2b8',2.5)
wd=bpy.data.worlds.new('w'); sc.world=wd; wd.use_nodes=True; wd.node_tree.nodes['Background'].inputs[0].default_value=(*lin('f4ece6'),1); wd.node_tree.nodes['Background'].inputs[1].default_value=.55
c=bpy.data.cameras.new('c'); cam=bpy.data.objects.new('c',c); sc.collection.objects.link(cam); sc.camera=cam; c.lens=float(os.environ.get('LENS',106)); c.sensor_fit='VERTICAL'; c.sensor_height=24; cam.location=(0,-10.4,2.3); cam.rotation_euler=(Vector((0,0,.90))-cam.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; cy=sc.cycles; cy.samples=SAMP; cy.use_denoising=True; cy.max_bounces=5; sc.render.film_transparent=True; sc.render.use_persistent_data=True
try: sc.cycles_curves.shape='RIBBONS'
except Exception as ex: print(ex)
pr=bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type='METAL'; pr.get_devices()
for d in pr.devices:d.use=True
cy.device='GPU'; sc.view_settings.view_transform='Standard'; sc.view_settings.exposure=.16; sc.render.resolution_x=int(SIZE*1.2); sc.render.resolution_y=SIZE; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
print('LEO verts',nv,'hairs',N)
# ---------- walking: every point follows its leg, the head or the tail ----------
FR=int(os.environ.get('FR',12)); piv.rotation_euler=(0,0,math.radians(float(os.environ.get('VIEW',-58)))); tau=2*math.pi; ST,STEP,HZ,AZ=.60,.36,.56,.10
ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
PHASE={(1,0):.75,(1,1):0.,(-1,0):.25,(-1,1):.5}
def deform(p,q,ph):
    """p: points, q: the root that decides what each point belongs to"""
    bob=.014*math.cos(2*tau*(ph+.05))-.012; hb=.013*math.cos(2*tau*(ph-.10)); pit=math.radians(1.6*math.sin(2*tau*(ph-.05))); o=p.copy(); o[:,2]+=bob
    sway=.012*math.sin(tau*ph); o[:,0]+=sway*np.clip((q[:,2]-.4)/.3,0,1)
    T,tt=taild(q.T); k=np.where((T<.08)&(q[:,1]>.85),tt,0)**1.6; o[:,0]+=k*.20*np.sin(tau*(ph-.35*tt)); o[:,1]+=k*.05*np.sin(2*tau*(ph-.3*tt))
    wh=ss((q[:,2]-.86)/.16)*ss((.42-q[:,1])/.14); y,z=p[:,1]-.05,p[:,2]-.95; o[:,1]+=wh*(y*math.cos(pit)-z*math.sin(pit)-y); o[:,2]+=wh*(y*math.sin(pit)+z*math.cos(pit)-z+hb-bob*.4)
    for i,(x0,y0,_f) in enumerate(LEGS):
        hind=int(y0>.4); f=(ph+PHASE[(1 if x0>0 else -1,hind)])%1
        if f<ST: ya,za,l=y0-STEP/2+STEP*f/ST,AZ,0
        else: t=(f-ST)/(1-ST); e=t*t*(3-2*t); l=math.sin(math.pi*t); ya,za=y0+STEP/2-STEP*e,AZ+.115*l
        r=np.hypot(q[:,0]-x0,q[:,1]-y0); side=(q[:,0]*x0>0)&((q[:,1]>.42)==bool(hind))
        w=side*ss((.63-q[:,2])/.25)*np.maximum(1-ss((r-.12)/.10),ss((.44-q[:,2])/.07))*(~((T<.08)&(tt>.1)&(q[:,1]>.95)))
        if not w.any(): continue
        L=HZ-AZ; h=np.array([y0,HZ+bob]); an=np.array([ya,za]); d=np.linalg.norm(an-h); kn=(h+an)/2+np.array([(1 if hind else -1)*(math.sqrt(max(0,L*L-d*d))*.62+.03*l),0])
        s_=(HZ-p[:,2])/L; u=np.clip(s_,0,1)[:,None]; C=(1-u)**2*h+2*u*(1-u)*kn+u*u*an; D=2*(1-u)*(kn-h)+2*u*(an-kn); D/=np.linalg.norm(D,axis=1,keepdims=True); off=(p[:,1]-y0)[:,None]
        # straight up the leg D=(0,-1); its side direction is +y
        a=np.arctan2(D[:,0],-D[:,1]); foot=-.75*l*(1 if f>ST and (f-ST)/(1-ST)<.6 else .55); a=a*(1-ss((s_-.72)/.28))+foot*ss((s_-.72)/.28); N_=np.c_[np.cos(a),np.sin(a)]; B_=np.c_[np.sin(a),-np.cos(a)]
        g=C+N_*off+B_*((np.maximum(s_-1,0)+np.minimum(s_,0))*L)[:,None]
        o[:,1]+=w*(g[:,0]-o[:,1]); o[:,2]+=w*(g[:,1]-o[:,2])
    return o
FACE=[]; bpy.context.view_layer.update()
for o in list(bpy.data.objects):
    if o.name.startswith(('eye','nose')):
        M=Leo.matrix_world.inverted()@o.matrix_world; o.data.transform(M); o.matrix_basis.identity(); q=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',q); FACE.append((o,q.reshape(-1,3)))
    elif o.name.startswith('w') and o.type=='CURVE': FACE.append((o,np.array([p.co[:3] for p in o.data.splines[0].points])))
HAIR=[(FUR,hp),(TUFT,TUFTP)]
def pose(ph):
    me.vertices.foreach_set('co',deform(co,co,ph).ravel()); me.update()
    for o,P_ in HAIR:
        n_,k_,_z=P_.shape; o.data.position_data.foreach_set('vector',deform(P_.reshape(-1,3),np.repeat(P_[:,0],k_,0),ph).astype(np.float32).ravel()); o.data.update_tag()
    for o,P_ in FACE:
        z=deform(P_,np.tile([0,-.3,1.2],(len(P_),1)),ph)
        if o.type=='CURVE':
            for i,p in enumerate(o.data.splines[0].points): p.co=(*z[i],1)
        else: o.data.vertices.foreach_set('co',z.ravel()); o.data.update()
cats=[o for o in bpy.data.objects if o.type in('MESH','CURVES','CURVE') and o!=fpl]
for an in ANG:
    pose(an/FR)
    for part in('cat','shadow'):
        fpl.hide_render=part=='cat'; cy.samples=SAMP if part=='cat' else 16; sc.render.resolution_percentage=100 if part=='cat' else 40
        for o in cats:o.visible_camera=part=='cat'
        sc.render.filepath=f'{OUT}/{part}{int(an):03d}.png'; bpy.ops.render.render(write_still=True)
if os.environ.get('SAVE'):
    for o in cats:o.visible_camera=True
    bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'])
