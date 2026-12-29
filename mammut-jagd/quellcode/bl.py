import bpy,numpy as np
def mesh_obj(name,V,F,N=None,col=None,mat=None,attrs=None,smooth=True):
    me=bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co',np.asarray(V,np.float32).ravel())
    k=F.shape[1]; me.loops.add(F.size); me.loops.foreach_set('vertex_index',F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start',np.arange(0,F.size,k,dtype=np.int32))
    me.update(calc_edges=True)
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    if col is not None: setattr_(me,'Cd','FLOAT_VECTOR','POINT',col)
    for a,(ty,v) in (attrs or {}).items(): setattr_(me,a,ty,'POINT',v)
    o=bpy.data.objects.new(name,me); bpy.context.scene.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def setattr_(d,name,ty,dom,v):
    a=d.attributes.get(name) or d.attributes.new(name,ty,dom)
    a.data.foreach_set('vector' if ty=='FLOAT_VECTOR' else 'value',np.asarray(v,np.float32).ravel())
def set_verts(o,V,vel=None):
    me=o.data; me.vertices.foreach_set('co',np.asarray(V,np.float32).ravel())
    if vel is not None: setattr_(me,'velocity','FLOAT_VECTOR','POINT',vel)
    me.update(); 
def hair_obj(name,P,radius,col,mat,rnd=None):
    n,K=P.shape[:2]; h=bpy.data.hair_curves.new(name); h.add_curves([K]*n)
    setattr_(h,'position','FLOAT_VECTOR','POINT',P); setattr_(h,'radius','FLOAT','POINT',np.broadcast_to(radius,(n,K)))
    setattr_(h,'Cd','FLOAT_VECTOR','CURVE',col)
    h.materials.append(mat); o=bpy.data.objects.new(name,h); bpy.context.scene.collection.objects.link(o); return o
def set_hair(o,P,vel=None):
    h=o.data; setattr_(h,'position','FLOAT_VECTOR','POINT',P)
    if vel is not None: setattr_(h,'velocity','FLOAT_VECTOR','POINT',vel)
    h.update_tag()
def mat(name):
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear(); out=nt.nodes.new('ShaderNodeOutputMaterial'); return m,nt,out
def principled(name,color=(.5,.5,.5),rough=.5,attr=None,**inp):
    m,nt,out=mat(name); b=nt.nodes.new('ShaderNodeBsdfPrincipled'); nt.links.new(b.outputs[0],out.inputs[0])
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Roughness'].default_value=rough
    for k,v in inp.items(): b.inputs[k.replace('_',' ')].default_value=v
    if attr: a=nt.nodes.new('ShaderNodeAttribute'); a.attribute_name=attr; nt.links.new(a.outputs['Vector'],b.inputs['Base Color'])
    return m
def hair_mat(name,rough=.38,tipmul=1.25,rootmul=.55,spec=.0):
    m,nt,out=mat(name); N=nt.nodes.new; l=nt.links.new
    a=N('ShaderNodeAttribute'); a.attribute_name='Cd'; hi=N('ShaderNodeHairInfo')
    mr=N('ShaderNodeMapRange'); mr.inputs['To Min'].default_value=rootmul; mr.inputs['To Max'].default_value=tipmul; l(hi.outputs['Intercept'],mr.inputs['Value'])
    sc=N('ShaderNodeVectorMath'); sc.operation='SCALE'; l(a.outputs['Vector'],sc.inputs[0]); l(mr.outputs[0],sc.inputs['Scale'])
    h=N('ShaderNodeBsdfHairPrincipled'); h.model='CHIANG'; h.parametrization='COLOR'; l(sc.outputs[0],h.inputs['Color'])
    h.inputs['Roughness'].default_value=rough; h.inputs['Radial Roughness'].default_value=.55; h.inputs['Random Roughness'].default_value=.2
    l(h.outputs[0],out.inputs[0]); return m
def sun(d,strength,color,ang=.6):
    from mathutils import Vector
    L=bpy.data.lights.new('sun','SUN'); L.energy=strength; L.color=color; L.angle=np.radians(ang); o=bpy.data.objects.new('sun',L); bpy.context.scene.collection.objects.link(o)
    o.rotation_mode='QUATERNION'; o.rotation_quaternion=Vector(d).to_track_quat('Z','Y'); return o   # d: direction TO the sun
def camera(): 
    c=bpy.data.cameras.new('cam'); c.clip_end=30000; c.clip_start=.02; o=bpy.data.objects.new('cam',c); s=bpy.context.scene; s.collection.objects.link(o); s.camera=o; o.rotation_mode='QUATERNION'; return o
def look(o,pos,tgt,lens=50,roll=0,dof=None,f=2.8):
    from mathutils import Vector,Quaternion
    p=Vector(pos); d=Vector(tgt)-p; q=d.to_track_quat('-Z','Y'); o.location=p; o.rotation_quaternion=q@Quaternion((0,0,1),roll); o.data.lens=lens
    o.data.dof.use_dof=dof is not None
    if dof is not None: o.data.dof.focus_distance=dof; o.data.dof.aperture_fstop=f
def cycles(w,h,spp,motion=False):
    s=bpy.context.scene; s.render.engine='CYCLES'; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100
    c=s.cycles; c.samples=spp; c.use_adaptive_sampling=False; c.use_denoising=True; c.denoiser='OPENIMAGEDENOISE'; c.use_light_tree=False; c.max_bounces=3; c.diffuse_bounces=1; c.glossy_bounces=2; c.transmission_bounces=2; c.transparent_max_bounces=6
    c.caustics_reflective=c.caustics_refractive=False; c.sample_clamp_indirect=3; s.render.use_motion_blur=motion; s.render.motion_blur_shutter=.5; s.render.use_persistent_data=True
    s.cycles_curves.shape='RIBBONS'; s.cycles_curves.subdivisions=2; s.view_settings.view_transform='AgX'; s.render.threads_mode='AUTO'
    return s
def clear(): bpy.ops.wm.read_factory_settings(use_empty=True)
def world(color,strength):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; b=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    b.inputs[0].default_value=(*color,1); b.inputs[1].default_value=strength; return w
