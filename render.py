"""Renders frames to r/<shot>/NNNN.png. Finished frames are skipped, so you can stop and resume.
python3 render.py            all shots
python3 render.py S1 S5      only these
python3 render.py --blend    save a .blend per shot, no rendering"""
import sys,time,os
from anim import *
ev=lambda a,b:list(range(a,b,2)); al=lambda a,b:list(range(a,b))
# shot: frames, and which of them use motion blur. comp.py fills in the skipped ones
JOBS={'S1':(ev(0,25)+al(25,38),lambda f:f>24),
      'S2':(al(0,41),lambda f:False),
      'S3':(ev(0,151)+al(151,200),lambda f:False),
      'S4':(al(0,18),lambda f:True),
      'S5':([0,2]+al(4,21)+ev(22,77)+al(77,84),lambda f:4<=f<=20 or f>76)}
def prepare(name):
    for o in C.scene.objects: o.animation_data_clear()
    O('cam').data.animation_data_clear(); O('fly').scale=(1,1,1); O('slipper').rotation_mode='XYZ'
    for n in('legFL','legFR','legML','legMR','legBL','legBR'): O(n).rotation_euler=(0,0,0); O(n).location=(0,0,0)
    bake(name,range(SH[name][1]),0); res(name,720,1280,8); C.scene.render.motion_blur_shutter=.45
    C.scene.frame_start=10; C.scene.frame_end=9+SH[name][1]
def render(path):
    r=C.scene.render; tmp=path[:-4]+'_tmp.png'; r.filepath=os.path.abspath(tmp); bpy.ops.render.render(write_still=True); os.replace(tmp,path)
if __name__=='__main__':
    args=[a for a in sys.argv[1:] if not a.startswith('--')] or ['S1','S2','S3','S4','S5','FZ']
    build(); C.scene.cycles.use_light_tree=False
    for m in D.materials:
        for l in list(m.node_tree.links):
            if l.to_socket.name=='Normal' and m.name not in('fleece','cloth'): m.node_tree.links.remove(l)
    if '--blend' in sys.argv:
        os.makedirs('blend',exist_ok=True)
        for n in JOBS: prepare(n); C.scene.frame_set(10); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('blend/%s.blend'%n),compress=True)
        sys.exit()
    for n in args:
        os.makedirs('r',exist_ok=True)
        if n=='FZ':   # full-size freeze frame
            if not os.path.exists('r/FZ.png'): prepare('S1'); res('S1',1080,1920,16); C.scene.render.use_motion_blur=False; C.scene.frame_set(45); render('r/FZ.png')
            continue
        frames,blur=JOBS[n]; todo=[f for f in frames if not os.path.exists('r/%s/%04d.png'%(n,f))]
        if not todo: continue
        os.makedirs('r/'+n,exist_ok=True); prepare(n)
        for f in todo:
            t=time.time(); C.scene.render.use_motion_blur=blur(f); C.scene.frame_set(f+10); render('r/%s/%04d.png'%(n,f)); print(n,f,round(time.time()-t,1),flush=True)
