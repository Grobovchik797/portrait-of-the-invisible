#!/usr/bin/env python3
"""Audit closed tube topology and identify proximal poles, without editing GLB."""
import base64, collections, hashlib, json, math, re, struct, sys
from pathlib import Path
from inspect_gallery_glb import load_glb

def dist(a,b):
    return math.dist(a,b)

def avg(points):
    return [sum(p[k] for p in points)/len(points) for k in range(3)]

def extract(j,binary,i):
    a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]
    fmt={5121:'B',5123:'H',5125:'I',5126:'f'}[a['componentType']]
    n={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
    st=struct.Struct('<'+fmt*n); stride=v.get('byteStride',st.size)
    start=v.get('byteOffset',0)+a.get('byteOffset',0)
    assert 'sparse' not in a and start+(a['count']-1)*stride+st.size<=len(binary)
    return [st.unpack_from(binary,start+k*stride) for k in range(a['count'])]

def inspect(j,binary):
    names=[m['name'] for m in j['meshes']]
    assert names[:5]==['Cell envelope']+[f'Sheathed polar flagellum {i}' for i in range(1,5)]
    body=extract(j,binary,j['meshes'][0]['primitives'][0]['attributes']['POSITION'])
    results=[]
    for i in range(1,5):
        m=j['meshes'][i]; assert len(m['primitives'])==1
        p=m['primitives'][0]; assert p.get('mode',4)==4
        pos=extract(j,binary,p['attributes']['POSITION'])
        faces=[v[0] for v in extract(j,binary,p['indices'])]
        edges=collections.Counter(); adj=[set() for _ in pos]
        for a,b,c in zip(faces[::3],faces[1::3],faces[2::3]):
            assert len({a,b,c})==3 and 0<=min(a,b,c)<=max(a,b,c)<len(pos)
            for u,v in [(a,b),(b,c),(c,a)]:
                edges[tuple(sorted((u,v)))]+=1; adj[u].add(v); adj[v].add(u)
        valences=collections.Counter(map(len,adj))
        max_degree=max(valences)
        caps=[k for k,a in enumerate(adj) if len(a)==max_degree]
        record=dict(mesh=i,name=m['name'],vertices=len(pos),triangles=len(faces)//3,edge_incidence=dict(collections.Counter(edges.values())),euler=len(pos)-len(edges)+len(faces)//3,valences=dict(valences),cap_candidates=caps[:12])
        if len(caps)!=2 or max_degree<=6:
            record['verified']=False; record['reason']='No unique pair of high-valence cap vertices'; results.append(record); continue
        dists=[min(dist(pos[c],b) for b in body) for c in caps]
        root,tip=sorted(caps,key=lambda c:dists[caps.index(c)])
        levels=[-1]*len(pos); levels[root]=0; q=collections.deque([root])
        while q:
            v=q.popleft()
            for w in adj[v]:
                if levels[w]<0: levels[w]=levels[v]+1; q.append(w)
        layers=[[] for _ in range(max(levels)+1)]
        for idx,l in enumerate(levels):
            if l>=0: layers[l].append(idx)
        sizes=[len(l) for l in layers]
        centers=[avg([pos[v] for v in l]) for l in layers]
        center_length=sum(dist(a,b) for a,b in zip(centers,centers[1:]))
        radii=[max(dist(pos[v],c) for v in l) for l,c in zip(layers,centers)]
        # Validate each interior ring has exactly two same-layer neighbours.
        ring_ok=all(sum(levels[w]==k for w in adj[v])==2 for k,l in enumerate(layers[1:-1],1) for v in l)
        closed=all(v==2 for v in edges.values())
        verified=closed and record['euler']==2 and min(levels)==0 and layers[-1]==[tip] and len(set(sizes[1:-1]))==1 and ring_ok and min(dists)<.1 and max(dists)>min(dists)+.5
        record.update(verified=verified,root_index=root,tip_index=tip,root=pos[root],tip=pos[tip],root_nearest_body_vertex=min(dists),tip_nearest_body_vertex=max(dists),layers=len(layers),ring_sizes=dict(collections.Counter(sizes[1:-1])),ring_ok=ring_ok,root_ring_indices=layers[1][:32],centerline_length=center_length,first_centers=centers[:3],last_centers=centers[-3:],max_ring_radius=max(radii),first_ring_radius=radii[1],root_layer_sha256=hashlib.sha256(struct.pack('<'+'H'*len(levels),*levels)).hexdigest() if min(levels)>=0 else None)
        results.append(record)
    return results

def main():
    lines=Path(sys.argv[1]).read_bytes().splitlines(keepends=True)
    assert len(lines)==20 and hashlib.sha256(lines[3]).hexdigest()=='cebce3295a4f103c4721552fca3fdcc5105b690ecef7c38f40b1396409e5de0d'
    hit=re.search(rb'\bDATA\s*=\s*([\'"])([A-Za-z0-9+/=]+)\1',lines[3]); assert hit
    j,b=load_glb(base64.b64decode(hit[2],validate=True))
    result=inspect(j,b)
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+'\n')
    print('TOPOLOGY_SUMMARY='+json.dumps(result,separators=(',',':')))
if __name__=='__main__':main()
