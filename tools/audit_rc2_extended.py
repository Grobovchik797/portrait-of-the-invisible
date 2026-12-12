"""Sampled numerical triangle contacts: body, epithelium, mucin, self and flagella.
No continuous collision guarantee; adjacent triangles sharing vertices excluded for self.
"""
import sys,json,numpy as np
from scipy.spatial import cKDTree
from audit_rc2_contacts import intersect
EPS=1e-8
class Mesh:
 def __init__(self,p,f):
  self.f=np.asarray(f).reshape(-1,3);self.t=np.asarray(p).reshape(-1,3)[self.f];self.lo=self.t.min(1);self.hi=self.t.max(1);self.c=self.t.mean(1);self.r=np.linalg.norm(self.t-self.c[:,None,:],axis=2).max(1);self.tree=cKDTree(self.c)
def contacts(a,b,selfcheck=False):
 if np.any(a.lo.min(0)>b.hi.max(0)+EPS) or np.any(b.lo.min(0)>a.hi.max(0)+EPS):return np.empty(0,dtype=int)
 if selfcheck:
  ij=a.tree.query_pairs(float(2*a.r.max()+EPS),output_type='ndarray');ia,ib=ij.T
 else:
  ij=a.tree.sparse_distance_matrix(b.tree,float(a.r.max()+b.r.max()+EPS),output_type='ndarray');ia,ib=ij['i'],ij['j']
 if not len(ia):return ia
 keep=np.all(np.maximum(a.lo[ia],b.lo[ib])<=np.minimum(a.hi[ia],b.hi[ib])+EPS,axis=1);ia,ib=ia[keep],ib[keep]
 if selfcheck:
  keep=~(a.f[ia,:,None]==b.f[ib,None,:]).any(axis=(1,2));ia,ib=ia[keep],ib[keep]
 if not len(ia):return ia
 return ia[intersect(a.t[ia],b.t[ib])]
def main():
 raw=json.load(open(sys.argv[1]));fixed={i:Mesh(m['p'],m['f']) for i,m in enumerate(raw['fixed']) if m};faces=[m['f'] for m in raw['frames'][0]];report=[]
 for i,frame in enumerate(raw['frames']):
  flags=[Mesh(m['p'],f) for m,f in zip(frame,faces)];rows=[]
  for k,a in enumerate(flags):
   body=contacts(a,fixed[0]);f=a.f[body];proximal=np.all((f<12*24)|(f==7440),axis=1)
   tissue={str(j):len(contacts(a,b)) for j,b in fixed.items() if j!=0};rows.append({'flag':k+1,'body_pairs':len(body),'body_outside_first12':int((~proximal).sum()),'epithelium_pairs':sum(v for j,v in tissue.items() if int(j)<=24),'mucin_pairs':sum(v for j,v in tissue.items() if int(j)>=25),'self_nonadjacent_pairs':len(contacts(a,a,True))})
  inter=sum(len(contacts(a,b)) for k,a in enumerate(flags) for b in flags[k+1:]);report.append({'phase':None if i==0 else (i-1)*30,'interflag_pairs':inter,'flags':rows});print('CONTACT_STATE='+json.dumps(report[-1]),flush=True)
 json.dump(report,open(sys.argv[2],'w'),indent=2)
if __name__=='__main__':main()
