"""Pose an articulated assembly doc: every joint to a value; children (and their descendants) move about the joint axis. Writes a posed ckpart."""
import sys,os,json,math,copy
import numpy as np
H=os.path.dirname(os.path.abspath(__file__))+'/'
def M(place): 
    m=np.eye(4); m[:3,0]=place['x']; m[:3,1]=place['y']; m[:3,2]=place['z']; m[:3,3]=place['o']; return m
def unM(m): return {'o':[float(v) for v in m[:3,3]],'x':[float(v) for v in m[:3,0]],'y':[float(v) for v in m[:3,1]],'z':[float(v) for v in m[:3,2]]}
def rot_about(origin,axis,deg):
    a=np.array(axis,float); a/=np.linalg.norm(a); t=math.radians(deg); c,s=math.cos(t),math.sin(t)
    K=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); R=np.eye(3)*c+(1-c)*np.outer(a,a)+s*K
    T=np.eye(4); T[:3,:3]=R; T[:3,3]=np.array(origin)-R@np.array(origin); return T
def axis_world(j):
    s=str(j['axis']); sg=-1 if s.startswith('-') else 1; ch=s.lstrip('+-').upper(); f=j['frame']
    v=f['z'] if ch=='NORMAL' else f[ch.lower()]; return [sg*c for c in v]
def pose(doc,values,tag='pose'):
    d=copy.deepcopy(doc); J=d['sand3dJoints']; comp={f['id']:f for f in d['features']}
    A={fid:np.eye(4) for fid in comp}
    done=set()
    def apply(j):
        if j['child'] in done: return
        par=j['parent']
        if par is not None:
            for pj in J:
                if pj['child']==par: apply(pj)
        v=values.get(j['name'],0.0)
        if j['kind']=='prismatic':
            ax=np.array(axis_world(j)); ax/=np.linalg.norm(ax); T=np.eye(4); T[:3,3]=ax*v
        else: T=rot_about(j['frame']['o'],axis_world(j),v)
        A[j['child']]=(A[par] if par else np.eye(4))@T
        done.add(j['child'])
    for j in J: apply(j)
    for fid,f in comp.items():
        f['place']=unM(A[fid]@M(f['place']))
    return d
def mid_values(doc,frac=0.6):
    vals={}
    for j in doc['sand3dJoints']:
        r=j['range']
        if j['kind']=='continuous' or not r: vals[j['name']]=45.0
        elif j['kind']=='prismatic': vals[j['name']]=r[0]+(r[1]-r[0])*frac
        else: vals[j['name']]=r[0]+(r[1]-r[0])*frac
    return vals
if __name__=='__main__':
    name=sys.argv[1]; doc=json.load(open(H+'art/out/%s.ckpart'%name))
    vals=mid_values(doc,float(sys.argv[2]) if len(sys.argv)>2 else 0.6)
    json.dump(pose(doc,vals),open(H+'art/out_pose/%s.ckpart'%name,'w')); print(name,vals)
