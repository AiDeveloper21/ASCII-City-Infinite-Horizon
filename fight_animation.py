"""Deterministic, time-based combat choreography for the articulated character rig.
Local +Y is forward. Positive shoulder/hip X rotates a hanging limb forward.
Angles are visual only; hit timing/range remain authoritative in mansion.py.
"""
from math import sin, pi

# right shoulder, elbow, left shoulder, elbow, right hip, knee,
# left hip, knee, torso lean, torso twist, root height offset
READY=(20,95,25,100,5,-12,8,-15,3,-5,0)
BLOCK=(42,92,42,92,8,-18,8,-18,7,0,-.025)
PUNCH=((0,READY),(.25,(8,105,30,100,-5,-10,12,-18,0,-18,-.014)),
       (.5,(85,8,25,105,12,-15,8,-12,9,22,-.02)),
       (.72,(55,65,25,100,8,-13,8,-15,5,10,-.01)),(1,READY))
KICK=((0,READY),(.25,(18,100,35,105,48,-105,8,-18,-9,-12,.005)),
      (.5,(10,100,36,95,86,-8,6,-10,-13,8,.03)),
      (.73,(18,95,29,100,48,-88,8,-15,-5,0,.01)),(1,READY))
HIT=(5,70,15,75,-8,-12,3,-10,-12,-12,-.02)

def mix(a,b,t):
    t=max(0.,min(1.,t));t=t*t*(3-2*t)
    return tuple(x+(y-x)*t for x,y in zip(a,b))

def sample(kind,phase):
    frames=PUNCH if kind=='punch' else KICK if kind=='kick' else None
    if frames is None:return BLOCK if kind=='block' else HIT if kind=='hit' else READY
    phase=max(0.,min(1.,phase))
    for (a,p),(b,q) in zip(frames,frames[1:]):
        if phase<=b:return mix(p,q,(phase-a)/(b-a))
    return READY

def moving_ready(phase):
    pose=list(READY);step=sin(phase)
    pose[4]=step*23;pose[6]=-step*23
    pose[5]=-max(0.,-step)*24;pose[7]=-max(0.,step)*24
    return tuple(pose)

def apply_pose(model,pose):
    for a,side,sign in model.limbs:
        i=(0 if side==1 else 2) if sign==-1 else (4 if side==1 else 6)
        a.SetOrientation(pose[i],side*6 if sign==-1 else 0,0)
        model.joints[(side,sign)].SetOrientation(pose[i+1],0,0)
    model.torso.SetOrientation(pose[8],0,pose[9])
    x,y,z=model.root.GetPosition();model.root.SetPosition(x,y,z+pose[10])
