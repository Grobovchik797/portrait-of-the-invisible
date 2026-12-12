"""Numerical triangle SAT for distinct flagella; sampled phases, not continuous CCD."""
import json,sys
import numpy as np
from scipy.spatial import cKDTree

def intersect(a,b,eps=1e-8):
    b=b-a[:,0:1];a=a-a[:,0:1]
    ea=np.roll(a,-1,axis=1)-a; eb=np.roll(b,-1,axis=1)-b
    na=np.cross(ea[:,0],ea[:,1]);nb=np.cross(eb[:,0],eb[:,1])
    axes=[na,nb]+[np.cross(ea[:,i],eb[:,j]) for i in range(3) for j in range(3)]
    axes += [np.cross(na,ea[:,i]) for i in range(3)]+[np.cross(nb,eb[:,i]) for i in range(3)]
    hit=np.ones(len(a),dtype=bool)
    for ax in axes:
        l=np.linalg.norm(ax,axis=1);valid=l>1e-18
        ax=ax/np.where(valid,l,1)[:,None]
        pa=np.einsum('nvc,nc->nv',a,ax);pb=np.einsum('nvc,nc->nv',b,ax)
        hit &= ~valid|((pa.max(1)+eps>=pb.min(1))&(pb.max(1)+eps>=pa.min(1)))
        if not hit.any():break
    return hit

def pair(a,b):
    ca=a.mean(1);cb=b.mean(1)
    ra=np.linalg.norm(a-ca[:,None,:],axis=2).max(1);rb=np.linalg.norm(b-cb[:,None,:],axis=2).max(1)
    ia=[];ib=[]
    for i,ns in enumerate(cKDTree(ca).query_ball_tree(cKDTree(cb),float(ra.max()+rb.max()+1e-8))):
        ia.extend([i]*len(ns));ib.extend(ns)
    ia=np.array(ia,dtype=int);ib=np.array(ib,dtype=int)
    if not len(ia):return 0,0
    low=np.maximum(a[ia].min(1),b[ib].min(1));high=np.minimum(a[ia].max(1),b[ib].max(1));keep=np.all(low<=high+1e-8,axis=1)
    ia,ib=ia[keep],ib[keep]
    return len(ia),int(intersect(a[ia],b[ib]).sum())

def main():
    raw=json.load(open(sys.argv[1]));faces=[np.asarray(m['f']).reshape(-1,3) for m in raw[0]];report=[]
    # Sanity-check intersecting and disjoint coplanar and crossing triangles.
    a=np.array([[[0.,0,0],[1,0,0],[0,1,0]]]*3)
    b=np.array([[[.1,.1,0],[.6,.1,0],[.1,.6,0]],[[2.,2,0],[3,2,0],[2,3,0]],[[.2,.2,-1],[.2,.2,1],[.6,.2,0]]])
    assert intersect(a,b).tolist()==[True,False,True]
    for i,frame in enumerate(raw):
        triangles=[np.asarray(m['p']).reshape(-1,3)[f] for m,f in zip(frame,faces)];pairs=[]
        for a in range(4):
            for b in range(a+1,4):
                n,k=pair(triangles[a],triangles[b]);pairs.append({'pair':[a+1,b+1],'candidates':n,'contacts':k})
        report.append({'phase':None if i==0 else (i-1)*30,'pairs':pairs,'contacts':sum(p['contacts'] for p in pairs)})
    print('CONTACTS='+json.dumps(report,separators=(',',':')))
    if len(sys.argv)>2:json.dump(report,open(sys.argv[2],'w'),indent=2)
if __name__=='__main__':main()
