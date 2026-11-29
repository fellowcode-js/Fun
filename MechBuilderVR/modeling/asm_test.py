import sys
sys.path.insert(0,"/home/claude/mechvr/build")
from build_mech import *
from production3d import render
def colorize_c(m):
    c=m.copy(); cols=[(0.7,0.7,0.7,1.0)]*len(c.verts)
    for fi,f in enumerate(c.faces):
        mat=c.materials[c.mats[fi]]; col=mat.color[:3]
        if any(e>0 for e in mat.emissive): col=tuple(min(1,x*1.2+0.15) for x in mat.emissive)
        for vi in f: cols[vi]=(*col,1.0)
    c.colors=cols; c.shading="custom"; return c
def shot(sel,path,size=520,views=("iso","iso_back","right","front")):
    m=assemble(sel,ao=False)
    return render.contact_sheet(colorize_c(m),path,size=size,views=views,shadows=True)
if __name__=="__main__":
    sel=dict(torso="torso_frame",legs="legs_biped",head="head_visor",back="back_thrust",arm_l="arm_std",arm_r="arm_heavy",weapon_l="wpn_autocannon",weapon_r="wpn_missile",shoulder_l="sh_plate",shoulder_r="sh_pod")
    shot(sel,"/tmp/asm1.png")
