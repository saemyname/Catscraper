"""Light, rigged Leo for the browser, built from the same shape and markings as leo3d_walk.py.
BODY=gouache|grain|pastel gives that look its own body (default: the felt Leo).
blender -b --factory-startup -P web_export.py -- OUTDIR"""
import sys, os
HERE=os.path.dirname(os.path.abspath(__file__)); DEST=os.path.abspath(sys.argv[sys.argv.index('--')+1])
sys.argv=sys.argv[:sys.argv.index('--')]+['--','/tmp','400','1','3000']                 # few hairs and no pictures: only shape, colours and the walk are needed
exec(compile(open(os.path.join(HERE,'leo3d_walk.py')).read(),'leo3d_walk.py','exec'),globals())
import bmesh
from mathutils import Matrix, kdtree
VERTS=6000; TEX=1024
# ---------- body shapes: every part is resized on its own, the joints follow ----------
BODY=os.environ.get('BODY',''); NAME='leo-web'+('-'+BODY if BODY else '')
D=dict(head=(1,1,1),up=0,fwd=0,ear=1,earw=1,body=(1,1,1),leg=1,thick=1,paw=1,tail=None,tailw=1,fur=1,eye=None,muz=1,cheek=0,step=1)
D.update({'':{},
 'gouache':dict(head=(.80,.86,.80),up=.03,fwd=-.03,ear=.74,earw=1.02,body=(1.10,1.08,1.10),leg=1.12,thick=1.10,paw=1.0,tail=[(0,.94,.80),(0,1.12,.80),(0,1.32,.90),(0,1.46,1.10),(0,1.46,1.34),(0,1.36,1.52)],tailw=1.22,fur=1.2,eye='iris',muz=1.05),
 'grain':dict(neck=1,earin=.075,jaw=.30,head=(.70,.74,.70),up=.17,fwd=-.10,ear=.90,earw=.90,body=(.74,1.12,.84),leg=1.55,thick=.66,paw=.74,tail=[(0,.94,.80),(0,1.14,.78),(0,1.36,.92),(0,1.46,1.22),(0,1.40,1.54),(0,1.52,1.84)],tailw=.66,fur=.62,eye='print',muz=.95,cheek=.03,step=1.25),
 'pastel':dict(head=(1.02,1.0,.92),up=-.02,fwd=0,ear=.56,earw=1.08,body=(1.24,.90,1.20),leg=.74,thick=1.16,paw=1.04,tail=[(0,.86,.86),(0,.98,.94),(0,1.07,1.05),(0,1.10,1.17),(0,1.08,1.29),(0,1.03,1.40)],tailw=1.30,fur=.9,eye='dot',muz=.92,cheek=-.04,step=.72)}[BODY])
LEG0=list(LEGS); HZ0,AZ0=HZ,AZ; TAIL1=catmull(D['tail']) if D['tail'] else TAIL
def weights(q):
    W={}; wh=ss((q[:,2]-.86)/.16)*ss((.42-q[:,1])/.14)
    wh=np.maximum(wh,ss((q[:,2]-.875)/.03)*ss((np.hypot(q[:,0],q[:,1]-.03)-.235)/.06)*ss((.17-q[:,1])/.10))   # the underside of the chin and cheeks goes with the head
    T,tt=taild(q.T); tw=(T<.08)&(q[:,1]>.85); W['head']=wh; tk=np.where(tw,ss((q[:,1]-.86)/.14),0)*(1-wh); W['tail']=tk; rest=1-wh-tk
    for x0,y0,yf in LEG0:
        hind=y0>.4; r=np.hypot(q[:,0]-x0,q[:,1]-y0); side=(q[:,0]*x0>0)&((q[:,1]>.42)==hind); w=side*ss((.63-q[:,2])/.25)*np.maximum(1-ss((r-.12)/.10),ss((.44-q[:,2])/.07))*(~tw)*(1-wh); W[(x0,y0)]=w; rest=rest-w
    W['body']=np.clip(rest,0,1); return W,tt
BZ=HZ0*(D['leg']-1)
def bodyT(p): b=D['body']; return np.c_[p[:,0]*b[0],.40+(p[:,1]-.40)*b[1],.69+(p[:,2]-.69)*b[2]+BZ]
HP0=np.array([0,.05,.95])
def headT(p):
    o=p.copy(); zz=p[:,2]+HD
    for s_ in(-1,1):                                            # ears first, from their own base
        b=np.array([s_*.275,-.06,1.60-HD]); t=np.array([s_*.47,-.07,2.19-HD])-b; L_=np.linalg.norm(t); t/=L_; d=p-b; v=d@t; k=ss((v/L_+.12)/.30)*(p[:,0]*s_>0)*(p[:,2]>1.60-HD-.12); al=np.outer(v,t); e=b+al*D['ear']+(d-al)*D['earw']-np.outer(ss((np.abs(p[:,0])-.06)/.24),[s_*D.get('earin',0),0,0]); o+=(e-p)*k[:,None]
    mz=ss((-.30-p[:,1])/.14)*ss((1.42-zz)/.10); c=np.array([0,-.36,1.30-HD]); o+=(c+(o-c)*D['muz']-o)*mz[:,None]
    if D['cheek']: k=ss((np.abs(p[:,0])-.18)/.2)*ss((1.52-zz)/.25); o[:,0]*=1-D['cheek']*2*k
    if D.get('jaw'):                                            # slim the lower face into the neck
        k=ss((1.34-p[:,2])/.42)*D['jaw']; o[:,0]*=1-k; o[:,2]+=ss((1.10-p[:,2])/.14)*.035
    h=np.array(D['head']); q=HP0+(o-HP0)*h; b=bodyT(HP0[None])[0]; return q-HP0+b+np.array([0,D['fwd'],D['up']])
def tailT(p,tt):
    n_=len(TAIL)-1; f=np.clip(tt,0,1)*n_; i=np.minimum(f.astype(int),n_-1); u=(f-i)[:,None]; a=TAIL[i]*(1-u)+TAIL[i+1]*u; b=bodyT(TAIL1[i]*(1-u)+TAIL1[i+1]*u) if D['tail'] else a; 
    if D['tail']: b[:,1:]=(TAIL1[i]*(1-u)+TAIL1[i+1]*u)[:,1:]+np.array([bodyT(np.array([[0,.9,.8]]))[0][1]-.94+.0,bodyT(np.array([[0,.9,.8]]))[0][2]-.80])
    return b+(p-a)*D['tailw']
def legxy(x0,y0): b=bodyT(np.array([[x0,y0,.5]]))[0]; return b[0]*(.96 if D['body'][0]>1 else 1),b[1]
def legT(p,x0,y0):
    X_,Y_=legxy(x0,y0); pw=ss((.20-p[:,2])/.12); k=D['thick']*(1-pw)+D['paw']*pw; z=p[:,2]*D['leg']*(1-pw)+(p[:,2]*D['paw'])*pw; return np.c_[X_+(p[:,0]-x0)*k,Y_+(p[:,1]-y0)*k,z]
def shape(p,root=None):
    q=p if root is None else root; W,tt=weights(q); o=headT(p)*W['head'][:,None]+tailT(p,tt)*W['tail'][:,None]+bodyT(p)*W['body'][:,None]
    for x0,y0,yf in LEG0: o+=legT(p,x0,y0)*W[(x0,y0)][:,None]
    return o
# ---------- light mesh with the smooth normals of the full one ----------
low=bpy.data.objects.new('Leo',me.copy()); sc.collection.objects.link(low)
bm=bmesh.new(); bm.from_mesh(low.data); bmesh.ops.triangulate(bm,faces=bm.faces); bm.to_mesh(low.data); bm.free()
dm=low.modifiers.new('d','DECIMATE'); dm.ratio=VERTS*2/len(low.data.polygons); dm.use_symmetry=True; dm.symmetry_axis='X'
bpy.context.view_layer.update(); lm=bpy.data.meshes.new_from_object(low.evaluated_get(bpy.context.evaluated_depsgraph_get())); low.modifiers.clear(); low.data=lm
for k in [k.name for k in lm.color_attributes]: lm.color_attributes.remove(lm.color_attributes[k])
if BODY:
    me.vertices.foreach_set('co',shape(co).ravel()); me.update(); no1=np.empty(nv*3); me.vertices.foreach_get('normal',no1); no1=no1.reshape(-1,3)
    if (no1*no).sum()<0: no1=-no1
else: no1=no
kd=kdtree.KDTree(nv); [kd.insert(c,i) for i,c in enumerate(co)]; kd.balance()
nl=len(lm.vertices); P0=np.array([v.co[:] for v in lm.vertices]); N0=np.array([np.mean([no[i] for _,i,_ in kd.find_n(v.co,6)],0) for v in lm.vertices]); N0/=np.linalg.norm(N0,axis=1,keepdims=True); N1=np.array([np.mean([no1[i] for _,i,_ in kd.find_n(v.co,6)],0) for v in lm.vertices]); N1/=np.linalg.norm(N1,axis=1,keepdims=True)
bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); bpy.context.view_layer.objects.active=low
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.004); bpy.ops.object.mode_set(mode='OBJECT')
for p in lm.polygons:p.use_smooth=True

# ---------- markings painted straight into the texture ----------
lm.calc_loop_triangles(); uv=np.array([l.uv[:] for l in lm.uv_layers[0].data]); pos=np.zeros((TEX,TEX,3)); nrm=np.zeros((TEX,TEX,3)); hitm=np.zeros((TEX,TEX),bool); aU=aW=0
for t in lm.loop_triangles:
    q=uv[list(t.loops)]*TEX-.5; v=list(t.vertices); d=(q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(q[1,1]-q[0,1]); aU+=abs(d)/2; aW+=t.area
    if abs(d)<1e-9: continue
    a0=np.maximum(np.floor(q.min(0)).astype(int)-1,0); a1=np.minimum(np.ceil(q.max(0)).astype(int)+1,TEX-1); gx,gy=np.meshgrid(np.arange(a0[0],a1[0]+1),np.arange(a0[1],a1[1]+1))
    b1=((gx-q[0,0])*(q[2,1]-q[0,1])-(q[2,0]-q[0,0])*(gy-q[0,1]))/d; b2=((q[1,0]-q[0,0])*(gy-q[0,1])-(gx-q[0,0])*(q[1,1]-q[0,1]))/d; b0=1-b1-b2; e=-.02; ins=(b0>=e)&(b1>=e)&(b2>=e); B_=np.stack([b0,b1,b2],-1)[ins]
    pos[gy[ins],gx[ins]]=B_@P0[v]; nrm[gy[ins],gx[ins]]=B_@N0[v]; hitm[gy[ins],gx[ins]]=True
texel=math.sqrt(aW/aU); SCALE=texel*TEX; pp=pos[hitm]; nn=nrm[hitm]; nn/=np.linalg.norm(nn,axis=1,keepdims=True)
img=np.zeros((TEX,TEX,3)); JT=[(0,0),(.35,.2),(-.3,.3),(.1,-.35)]                                              # four samples per texel, soft marking edges
rn=np.cross(nn,[.3,.5,.81]); rn/=np.linalg.norm(rn,axis=1,keepdims=True); rb=np.cross(nn,rn); img[hitm]=np.mean([colour(pp+(rn*j+rb*k)*texel,paint(pp+(rn*j+rb*k)*texel,nn)) for j,k in JT],0)
f=hitm.copy()
for _ in range(24):
    acc=np.zeros_like(img); cnt=np.zeros((TEX,TEX,1))
    for dy,dx in((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)): s_=np.roll(f,(dy,dx),(0,1)); acc+=np.roll(img,(dy,dx),(0,1))*s_[...,None]; cnt+=s_[...,None]
    g_=(~f)&(cnt[...,0]>0); img[g_]=(acc/np.maximum(cnt,1))[g_]; f|=g_
img[~f]=OR; srgb=np.where(img<=.0031308,img*12.92,1.055*np.clip(img,0,1)**(1/2.4)-.055)
im=bpy.data.images.new('leo_coat',TEX,TEX); im.pixels.foreach_set(np.concatenate([srgb,np.ones((TEX,TEX,1))],2).astype(np.float32).ravel()); im.update(); im.pack()
mt=bpy.data.materials.new('coat'); mt.use_nodes=True; tn=mt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image=im; pb=mt.node_tree.nodes['Principled BSDF']; mt.node_tree.links.new(tn.outputs[0],pb.inputs['Base Color']); pb.inputs['Roughness'].default_value=.95; lm.materials.clear(); lm.materials.append(mt)
# ---------- fur direction, fur length and soft shade, one value per vertex ----------
bp,bn=P0,N0; N=nl; mk=paint(bp,bn); hd=(bp[:,2]>.95)&(bp[:,1]<.30); lg=np.clip((.56-bp[:,2])/.12,0,1)[:,None]
fl=np.where(hd[:,None],np.c_[bp[:,0]*1.3,(bp[:,1]+.5)*.9,(bp[:,2]-1.36+HD)*.6],np.c_[bp[:,0]*.3,np.full(N,.95),np.full(N,-.30)]*(1-lg)+np.array([0,.1,-1.])*lg)
_,_,vv,_=ear((np.abs(bp[:,0]),bp[:,1],bp[:,2]+HD)); isear=hd&(vv>.2)&(bp[:,2]>1.72-HD); fl[isear]=[0,0,1]; T,tt=taild(bp.T); tl=(T<.03)&(tt>.10)&(bp[:,1]>.9); ti=(np.clip(tt*(len(TAIL)-1),0,len(TAIL)-2)).astype(int); fl[tl]=(TAIL[ti+1]-TAIL[ti])[tl]
fl-=bn*(fl*bn).sum(1,keepdims=True); fl/=np.linalg.norm(fl,axis=1,keepdims=True)+1e-6
ln=np.full(N,.036); ln[isear]=.022; ln[(mk==2)&~hd&(bp[:,2]>.4)]=.046; ln[hd&(np.abs(bp[:,0])>.36)&(bp[:,2]<1.5-HD)]=.050; ln[bp[:,2]<.2]=.024; ln[tl]=.044; ln[hd&(bp[:,1]<-.36)]=.024
def sdf(p):
    i=(p-lo)/VX; i0=np.clip(np.floor(i).astype(int),0,np.array(F.shape)-2); w=np.clip(i-i0,0,1); r=0
    for a_ in(0,1):
        for b_ in(0,1):
            for c_ in(0,1): r=r+F[i0[:,0]+a_,i0[:,1]+b_,i0[:,2]+c_]*np.abs(1-a_-w[:,0])*np.abs(1-b_-w[:,1])*np.abs(1-c_-w[:,2])
    return np.minimum(r,p[:,2])
ao=np.ones(N)
for d_,k_ in((.05,.9),(.11,.7),(.20,.5),(.32,.35)): ao-=k_*np.clip(d_-sdf(bp+bn*d_),0,d_)/d_*.42
ao=np.clip(ao,.25,1)
def attr(m,n_,v):
    a_=m.attributes.new(n_,'FLOAT_COLOR' if v.shape[1]==4 else 'FLOAT_VECTOR','POINT'); a_.data.foreach_set('color' if v.shape[1]==4 else 'vector',v.astype(np.float32).ravel())
yup=lambda v:np.c_[v[:,0],v[:,2],-v[:,1]]                                                                    # custom values are not turned by the exporter
attr(lm,'_FLOW',yup(fl)); attr(lm,'_LENAO',np.c_[ln*D['fur'],ao,np.arange(N)]); attr(lm,'_REST',yup(bp))
P1=shape(P0) if BODY else P0; TAILK=.49*np.clip(tt,0,1)*np.where((T<.08)&(bp[:,1]>.85),ss((bp[:,1]-.86)/.14),0)
if D.get('neck'):                                                # one smooth curve from the crown and jaw down to the shoulders
    y_,z_=P0[:,1],P0[:,2]; free=(z_>.79)&(z_<.965+.27*ss((y_+.22)/.26)+.20*ss((np.abs(P0[:,0])-.24)/.16)*ss((y_+.40)/.15))&(y_<.62)&(np.abs(P0[:,0])<.6)
    e_=np.array([e.vertices[:] for e in lm.edges]); w_=1/np.maximum(np.linalg.norm(P0[e_[:,0]]-P0[e_[:,1]],axis=1),.004)
    near=free.copy(); near[e_[free[e_].any(1)].ravel()]=True; ring=near.copy(); ring[e_[near[e_].any(1)].ravel()]=True
    ri=np.nonzero(near)[0]; ci=np.nonzero(ring)[0]; cm=np.full(nl,-1); cm[ci]=np.arange(len(ci)); rm=np.full(nl,-1); rm[ri]=np.arange(len(ri)); Lp=np.zeros((len(ri),len(ci))); dg_=np.zeros(nl)
    np.add.at(dg_,e_.ravel(),np.repeat(w_,2))
    for a_,b_ in((0,1),(1,0)): k=near[e_[:,a_]]; Lp[rm[e_[k,a_]],cm[e_[k,b_]]]=-w_[k]/dg_[e_[k,a_]]
    Lp[np.arange(len(ri)),cm[ri]]=1; fc=free[ci]; A_=Lp[:,fc]; B_=-Lp[:,~fc]@P1[ci[~fc]]; P1[ci[fc]]=np.linalg.lstsq(A_,B_,rcond=None)[0]; print('NECK',int(free.sum()))
    lm.vertices.foreach_set('co',P1.ravel()); lm.update(); vn_=np.empty(nl*3); lm.vertices.foreach_get('normal',vn_); vn_=vn_.reshape(-1,3); N1[near]=vn_[near]; ao[near]=np.maximum(ao[near],.88)
    lm.attributes['_LENAO'].data.foreach_set('vector',np.c_[ln*D['fur'],ao,np.arange(N)+TAILK].astype(np.float32).ravel())
lm.vertices.foreach_set('co',P1.ravel()); lm.update(); lm.normals_split_custom_set_from_vertices(N1.tolist())
if BODY:
    LEGS=[(*legxy(x0,y0),yf) for x0,y0,yf in LEG0]; HZ=HZ0*D['leg']; AZ=AZ0*(D['leg']*.5+D['paw']*.5); STEP=STEP*D['step']; HP1=tuple(headT(HP0[None])[0])
# ---------- skeleton ----------
ad=bpy.data.armatures.new('LeoRig'); rig=bpy.data.objects.new('LeoRig',ad); sc.collection.objects.link(rig); bpy.context.view_layer.objects.active=rig; bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
def bone(n_,h,t,par=None): b=ad.edit_bones.new(n_); b.head=h; b.tail=t; b.parent=ad.edit_bones[par] if par else None; return n_
bone('root',(0,.4,0),(0,.4,.2)); bone('body',tuple(bodyT(np.array([[0,.75,.69]]))[0]),tuple(bodyT(np.array([[0,.05,.69]]))[0]),'root'); HP=HP1 if BODY else (0,.05,.95); bone('body_end',(0,.05,.69),(0,.05,.75),'root') if False else None; bone('head',HP,(HP[0],HP[1],HP[2]+.45),'body')
TT=np.linspace(.08,1,6); tp=lambda u:TAIL[min(int(round(u*(len(TAIL)-1))),len(TAIL)-1)]; TJ=[Vector(tailT(np.array([tp(u)]),np.array([u]))[0]) if BODY else Vector(tp(u)) for u in TT]
for i in range(5): bone(f'tail{i+1}',TJ[i],TJ[i+1],f'tail{i}' if i else 'body')
HM=(HZ+AZ)/2; LN=[]
for x0,y0,yf in LEGS:
    s=('hind' if y0>.4 else 'front')+('L' if x0>0 else 'R'); LN.append(s); bone(s+'_up',(x0,y0,HZ),(x0,y0,HM),'body'); bone(s+'_low',(x0,y0,HM),(x0,y0,AZ),s+'_up'); bone(s+'_paw',(x0,y0,AZ),(x0,y0-.14,AZ-.03),s+'_low')
bpy.ops.object.mode_set(mode='OBJECT')
# weights, from the same rules as the drawn walk
W={}; q=P0; wh=ss((q[:,2]-.86)/.16)*ss((.42-q[:,1])/.14); T,tt=taild(q.T); tw=(T<.08)&(q[:,1]>.85); rest=1-wh; W['head']=wh
tk=np.where(tw,ss((q[:,1]-.86)/.14),0); mid=(TT[:-1]+TT[1:])/2
for i in range(5):
    lo_=1. if i==0 else ss((tt-(TT[i]-.07))/.14); hi_=0. if i==4 else ss((tt-(TT[i+1]-.07))/.14); W[f'tail{i+1}']=tk*np.clip(lo_-hi_,0,1)*rest
rest=rest*(1-tk)
for (x0,y0,yf),s in zip(LEG0,LN):
    hind=y0>.4; r=np.hypot(q[:,0]-x0,q[:,1]-y0); side=(q[:,0]*x0>0)&((q[:,1]>.42)==hind); w=side*ss((.63-q[:,2])/.25)*np.maximum(1-ss((r-.12)/.10),ss((.44-q[:,2])/.07))*(~tw)
    s_=(HZ0-q[:,2])/(HZ0-AZ0); a_=ss((s_-.28)/.44); b_=ss((s_-.72)/.28); w=w*(1-wh); W[s+'_up']=w*(1-a_); W[s+'_low']=w*(a_-b_*a_); W[s+'_paw']=w*b_*a_; rest=rest-w*(1-tk)
W['body']=np.clip(rest,0,1)
for n_,w in W.items():
    vg=low.vertex_groups.new(name=n_)
    for i in np.nonzero(w>.004)[0]: vg.add([int(i)],float(w[i]),'REPLACE')
# ---------- face: eyes, nose, whiskers and ear tufts, all on the head ----------
parts=[]; dg=bpy.context.evaluated_depsgraph_get(); BALD=[]
for o,P_ in FACE:
    if o.type=='CURVE': o.data.bevel_resolution=0
    else:
        BALD.append(P_.mean(0).tolist()); d_=o.modifiers.new('d','DECIMATE'); d_.ratio=.22
bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
for o,P_ in FACE:
    if D['eye']=='print' and not o.name.startswith(('w','nose')) and np.abs(P_.mean(0)[0])>.1: continue                 # these eyes are printed into the fur in styles.js
    m_=bpy.data.meshes.new_from_object(o.evaluated_get(dg)); m_.transform(Leo.matrix_world.inverted()@o.matrix_world); 
    z_=np.empty(len(m_.vertices)*3); m_.vertices.foreach_get('co',z_); z_=z_.reshape(-1,3); mt_=o.data.materials[0]
    if BODY:
        c_=z_.mean(0); c1=headT(c_[None])[0]
        if o.name.startswith('w'): root_=z_[np.argmin(np.abs(z_[:,0]))]; z1=headT(root_[None])[0]+(z_-root_)*{'grain':1.0,'gouache':1.05,'pastel':.62}[BODY]
        elif o.name.startswith('nose'): z1=c1+(z_-c_)*{'grain':.62,'gouache':.78,'pastel':.80}[BODY]
        else:
            s_=np.sign(c_[0]); fw=np.array(eR if s_>0 else eL)*0+np.array((eM if s_>0 else eN)[:]); fw/=np.linalg.norm(fw); e=z_-c_
            if D['eye']=='dot': z1=c1+e*np.array([.92,.9,.92])
            else:
                big=1.42 if D['eye']=='iris' else 1.12; tilt=s_*(.10 if D['eye']=='iris' else .42); sx,sz=(1.12,1.0) if D['eye']=='iris' else (1.45,.72)
                f_=e.copy(); f_[:,0]*=sx; f_[:,2]*=sz; r_=np.c_[f_[:,0]*math.cos(tilt)-f_[:,2]*math.sin(tilt),f_[:,1],f_[:,0]*math.sin(tilt)+f_[:,2]*math.cos(tilt)]
                m2=m_.copy(); m2.vertices.foreach_set('co',(c1+r_*big).ravel()); m2.materials.clear(); im_=bpy.data.materials.get('iris') or mat('iris',.3,None,'f2b81c',coat=.3); m2.materials.append(im_); parts.append(m2)
                z1=c1+fw*.012*big+e*np.array([.86,1,.80] if D['eye']=='iris' else [.80,1,.66])*big*.86
        m_.vertices.foreach_set('co',z1.ravel()); m_.update()
    m_.materials.clear(); m_.materials.append(mt_); parts.append(m_)
tv,tf=[],[]
for k,h_ in enumerate(TUFTP[::2]):
    r_=.0065
    for j,i in enumerate((0,2,4,5)): c_=h_[i]; w_=r_*(1-.92*i/5); tv+=[(c_[0]-w_,c_[1],c_[2]),(c_[0]+w_,c_[1],c_[2])]
    b_=len(tv)-8; tf+=[(b_+2*j,b_+2*j+1,b_+2*j+3,b_+2*j+2) for j in range(3)]
tv=headT(np.array(tv)).tolist() if BODY else tv; m_=bpy.data.meshes.new('tuft'); m_.from_pydata(tv,[],tf); tm=mat('tuft',.9,None,'fff3de'); tm.use_backface_culling=False; m_.materials.append(tm); m_.normals_split_custom_set([Vector((0,-.75,.66))]*len(m_.loops)) ; parts.append(m_)
fo=[]
for m_ in parts:
    o=bpy.data.objects.new('p',m_); sc.collection.objects.link(o); fo.append(o)
bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in fo]; bpy.context.view_layer.objects.active=fo[0]; bpy.ops.object.join(); face=fo[0]; face.name='LeoFace'
face.vertex_groups.new(name='head').add(list(range(len(face.data.vertices))),1,'REPLACE')
for o in(low,face): o.parent=rig; md=o.modifiers.new('rig','ARMATURE'); md.object=rig
# ---------- walk (same steps as leo3d_walk.py) and a quiet stand ----------
BN=[b.name for b in ad.bones]; RM={b.name:b.matrix_local.copy() for b in ad.bones}; RH={b.name:b.head_local.copy() for b in ad.bones}
def place(n_,to,rot): return Matrix.Translation(to)@rot@Matrix.Translation(-RH[n_])@RM[n_]
RX=lambda a:Matrix.Rotation(a,4,'X')
def tail_pts(ph,off,amt,quiet): return [Vector((TJ[i].x+off[0]+(TT[i]**1.6)*amt*math.sin(tau*(ph-.35*TT[i])),TJ[i].y+off[1]+(0 if quiet else (TT[i]**1.6)*.05*math.sin(2*tau*(ph-.3*TT[i]))),TJ[i].z+off[2])) for i in range(6)]
def tail_mats(M,J):
    for i in range(5): M[f'tail{i+1}']=place(f'tail{i+1}',J[i],(TJ[i+1]-TJ[i]).rotation_difference(J[i+1]-J[i]).to_matrix().to_4x4())
def walk(ph):
    M={'root':RM['root'].copy()}; bob=.014*math.cos(2*tau*(ph+.05))-.012; hb=.013*math.cos(2*tau*(ph-.10)); pit=math.radians(1.6*math.sin(2*tau*(ph-.05))); sw=.012*math.sin(tau*ph); off=Vector((sw,0,bob))
    M['body']=Matrix.Translation(off)@RM['body']; M['head']=place('head',Vector(HP)+off+Vector((0,0,hb-bob*.4)),RX(pit)); tail_mats(M,tail_pts(ph,off,.20,False))
    for (x0,y0,_f),s in zip(LEGS,LN):
        hind=y0>.4; f_=(ph+PHASE[(1 if x0>0 else -1,int(hind))])%1
        if f_<ST: ya,za,l=y0-STEP/2+STEP*f_/ST,AZ,0
        else: t_=(f_-ST)/(1-ST); e_=t_*t_*(3-2*t_); l=math.sin(math.pi*t_); ya,za=y0+STEP/2-STEP*e_,AZ+.115*l
        LL=HZ-AZ; h=np.array([y0,HZ+bob]); an=np.array([ya,za]); d_=np.linalg.norm(an-h); kn=(h+an)/2+np.array([(1 if hind else -1)*(math.sqrt(max(0,LL*LL-d_*d_))*.62+.03*l),0]); C=.25*h+.5*kn+.25*an; an_=lambda v:math.atan2(v[0],-v[1])
        M[s+'_up']=place(s+'_up',Vector((x0,*h)),RX(an_(C-h))); M[s+'_low']=place(s+'_low',Vector((x0,*C)),RX(an_(an-C))); M[s+'_paw']=place(s+'_paw',Vector((x0,*an)),RX(-.75*l*(1 if f_>ST and (f_-ST)/(1-ST)<.6 else .55)))
    return M
def stand(ph):
    b=.006*math.sin(2*tau*ph); off=Vector((0,0,b)); M={n_:RM[n_].copy() for n_ in BN}; M['body']=Matrix.Translation(off)@RM['body']
    M['head']=place('head',Vector(HP)+off*1.6,Matrix.Rotation(math.radians(7*math.sin(tau*ph)),4,'Z')@Matrix.Rotation(math.radians(3.5*math.sin(tau*ph+.9)),4,'Y')@RX(math.radians(1.5*math.sin(2*tau*ph)))); tail_mats(M,tail_pts(ph,off,.26,True)); return M
sc.render.fps=24; rig.animation_data_create(); ORDER=[b.name for b in ad.bones]
for b in rig.pose.bones:b.rotation_mode='QUATERNION'
def bake(name,fn,fr):
    ac=bpy.data.actions.new(name); ac.use_fake_user=True; rig.animation_data.action=ac; prev={}
    for k in range(fr+1):
        M=fn((k%fr)/fr)
        for n_ in ORDER:
            b=rig.pose.bones[n_]; pr_=b.parent; b.matrix_basis=ad.bones[n_].convert_local_to_pose(M[n_],RM[n_],parent_matrix=M[pr_.name],parent_matrix_local=RM[pr_.name],invert=True) if pr_ else RM[n_].inverted()@M[n_]
            r_=b.rotation_quaternion.copy()
            if n_ in prev and prev[n_].dot(r_)<0: b.rotation_quaternion=-r_
            prev[n_]=b.rotation_quaternion.copy(); b.keyframe_insert('location',frame=k); b.keyframe_insert('rotation_quaternion',frame=k)
    return ac
if BODY=='grain':                                                # jump, and the resting poses sculpted in poses.py
    sys.path.insert(0,HERE); import poses,json
    poses.HP=np.array(HP); poses.TJ=np.array([v[:] for v in TJ]); EE=np.array([e.vertices[:] for e in lm.edges]); FF=[tuple(p.vertices) for p in lm.polygons]; SHAPES=poses.make(P1,W,EE,tt); KIND=['mid','slim','fat']; NAMES=['stand','sit','loaf','roll']
    WM=np.stack([np.where(W[n_]>.004,W[n_],0) if n_ in W else np.zeros(nl) for n_ in BN],1); WM[WM<np.sort(WM,1)[:,-4][:,None]]=0; WM/=WM.sum(1,keepdims=True); raw=b''; worst=0
    for kd_ in KIND:
        for nm in NAMES:
            Z=SHAPES[kd_,nm]; mm=bpy.data.meshes.new('z'); mm.from_pydata(Z.tolist(),[],FF); mm.update(); vn=np.empty(nl*3); mm.vertices.foreach_get('normal',vn); vn=vn.reshape(-1,3); A=np.tile(np.eye(3),(nl,1,1)); t_=np.zeros((nl,3)); hR=np.eye(3)
            if nm!='stand':
                A[:]=0
                Bn=poses.bones(nm); hR=Bn['head'][0]
                for i,n_ in enumerate(BN):
                    R_,o1,o0=Bn.get(n_,(np.eye(3),np.zeros(3),np.zeros(3))); A+=WM[:,i,None,None]*R_; t_+=WM[:,i,None]*(o1-R_@o0)
            hw=W['head'][:,None]; vn=vn*(1-hw)+(N1@hR.T)*hw
            if kd_=='mid' and nm=='stand': vn=N1
            Ai=np.linalg.inv(A); worst=max(worst,np.abs(Ai).max()); p_=np.einsum('nij,nj->ni',Ai,Z-t_); n1=np.einsum('nij,nj->ni',Ai,vn); n1/=np.linalg.norm(n1,axis=1,keepdims=True); SC=4.
            raw+=np.clip(np.round(yup(p_)/SC*32767),-32767,32767).astype('<i2').tobytes()+np.round(yup(n1)*127).astype('i1').tobytes()+(b'\0'*((-nl*3)%4))
    open(os.path.join(DEST,'leo-poses.bin'),'wb').write(np.array([nl,len(KIND),len(NAMES),0],'<u4').tobytes()+raw); print('WEB poses',len(raw),'worst inverse %.2f'%worst)
    def rest(nm):
        def f(ph):
            M={n_:RM[n_].copy() for n_ in BN}; q_=poses.POSES[nm]; b=math.sin(2*tau*ph); mv=nm!='roll'
            M['head']=place('head',Vector(q_.head)+Vector((0,0,.006*b)),(Matrix.Rotation(math.radians(9*math.sin(tau*ph)),4,'Z') if mv else Matrix.Identity(4))@Matrix(q_.hr.tolist()).to_4x4()@(Matrix.Rotation(math.radians(3*math.sin(tau*ph+.9)),4,'Y') if mv else Matrix.Identity(4)))
            for i in range(5): M[f'tail{i+1}']=place(f'tail{i+1}',Vector(q_.tail[i]),Matrix(poses.bones(nm)[f'tail{i+1}'][0].tolist()).to_4x4())
            return M
        return f
    for nm in NAMES[1:]: bake(nm,rest(nm),120)
    kf=lambda t,ks:float(np.interp(t,[k[0] for k in ks],[k[1] for k in ks]))
    def smooth_(t,ks): return sum(kf(min(max(t+d_,0),1),ks) for d_ in(-.03,-.015,0,.015,.03))/5
    CB=Vector((0,.43,.98))
    def jump(t):
        k=lambda ks:smooth_(t,ks); M={'root':RM['root'].copy()}; dn=k([(0,0),(.20,-.30),(.27,-.26),(.36,.02),(.60,.0),(.72,-.06),(.80,-.26),(1,0)]); pit=k([(0,0),(.20,4),(.30,-24),(.40,-20),(.55,4),(.66,17),(.78,3),(1,0)]); air=k([(.24,0),(.36,1),(.60,1),(.70,0)]); airf=k([(.18,0),(.28,1),(.60,1),(.67,0)]); late=k([(.34,0),(.60,1)])
        Sb=Matrix.Translation(CB+Vector((0,0,dn)))@RX(math.radians(pit))@Matrix.Translation(-CB); M['body']=Sb@RM['body']; M['head']=place('head',Sb@Vector(HP),RX(math.radians(pit*.35))); J=[Sb@(TJ[i]+Vector((0,.10*air*TT[i],-.35*air*TT[i]*TT[i]))) for i in range(6)]; tail_mats(M,J); LL=HZ-AZ
        for (x0,y0,_f),s in zip(LEGS,LN):
            hind=y0>.4; h3=Sb@Vector((x0,y0,HZ)); h=np.array([h3.y,h3.z]); g_=np.array([y0,AZ]); a0,a1=(np.array([.62,-.78])*.97,np.array([-.10,-1.])*.60) if hind else (np.array([-.55,-.80])*.62,np.array([-.55,-.83])*.90); w_=air if hind else airf; an=g_*(1-w_)+(h+LL*(a0*(1-late)+a1*late))*w_; v=an-h; d_=np.linalg.norm(v)
            if d_>LL*.995: an=h+v/d_*LL*.995; d_=LL*.995
            kn=(h+an)/2+np.array([(1 if hind else -1)*math.sqrt(max(0,LL*LL-d_*d_))*.55,0]); C=.25*h+.5*kn+.25*an; an_=lambda v:math.atan2(v[0],-v[1])
            M[s+'_up']=place(s+'_up',Vector((x0,*h)),RX(an_(C-h))); M[s+'_low']=place(s+'_low',Vector((x0,*C)),RX(an_(an-C))); M[s+'_paw']=place(s+'_paw',Vector((x0,*an)),RX((.7 if hind else -.5)*w_*(1-late*.6)))
        return M
    bake('jump',jump,30)
    def creep(ph):                                                 # low walk, to fit through a door
        dr=.40; M={'root':RM['root'].copy()}; bob=.010*math.cos(2*tau*(ph+.05)); off=Vector((.012*math.sin(tau*ph),0,bob-dr)); M['body']=Matrix.Translation(off)@RM['body']; M['head']=place('head',Vector(HP)+off+Vector((0,-.09,-.27)),RX(math.radians(4+1.5*math.sin(2*tau*ph))))
        J=[TJ[0]+off]
        for i,a_ in enumerate((-14,-4,8,20,34)): L_=(TJ[i+1]-TJ[i]).length; w_=.10*math.sin(tau*(ph-.12*i)); J.append(J[-1]+Vector((w_*L_,math.cos(math.radians(a_))*L_,math.sin(math.radians(a_))*L_)))
        tail_mats(M,J); LL=HZ-AZ
        for (x0,y0,_f),s in zip(LEGS,LN):
            hind=y0>.4; f_=(ph+PHASE[(1 if x0>0 else -1,int(hind))])%1
            if f_<ST: ya,za,l=y0-STEP/2+STEP*f_/ST,AZ,0
            else: t_=(f_-ST)/(1-ST); e_=t_*t_*(3-2*t_); l=math.sin(math.pi*t_); ya,za=y0+STEP/2-STEP*e_,AZ+.07*l
            h=np.array([y0,HZ+bob-dr]); an=np.array([ya,za]); d_=np.linalg.norm(an-h); kn=(h+an)/2+np.array([(1 if hind else -1)*math.sqrt(max(0,LL*LL-d_*d_))*.36,0]); C=.25*h+.5*kn+.25*an; an_=lambda v:math.atan2(v[0],-v[1])
            M[s+'_up']=place(s+'_up',Vector((x0,*h)),RX(an_(C-h))); M[s+'_low']=place(s+'_low',Vector((x0,*C)),RX(an_(an-C))); M[s+'_paw']=place(s+'_paw',Vector((x0,*an)),RX(-.5*l))
        return M
    bake('creep',creep,24)
A2=bake('stand',stand,120); A1=bake('walk',walk,24); sc.frame_start,sc.frame_end=0,24
# how far the light rig drifts from the original walk
err=[]
for k in(0,5,10,15,20):
    sc.frame_set(k); e_=low.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; z=np.empty(nl*3); e_.vertices.foreach_get('co',z); err.append(np.linalg.norm(z.reshape(-1,3)-deform(P0,P0,k/24),axis=1))
err=np.array(err); BODY or print('DRIFT mean %.4f p99 %.4f max %.4f'%(err.mean(),np.percentile(err,99),err.max()))
for o in list(bpy.data.objects):
    if o not in(low,face,rig): bpy.data.objects.remove(o)
os.makedirs(DEST,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DEST,NAME+'.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=os.path.join(DEST,NAME+'.glb'),export_format='GLB',export_attributes=True,export_image_format='WEBP',export_animation_mode='ACTIONS',export_optimize_animation_size=True,export_yup=True,export_apply=False)
print('WEB verts',nl,'tris',len(lm.loop_triangles),'face',len(face.data.vertices),'uvscale',SCALE,'bald',[[round(c,4) for c in(b[0],b[2],-b[1])] for b in BALD],os.path.getsize(os.path.join(DEST,NAME+'.glb')))
