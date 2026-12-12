#!/usr/bin/env python3
"""Read embedded GLB metadata and exact accessor fingerprints, never print payloads."""
import base64, hashlib, json, re, struct, sys
from pathlib import Path

def sha(b):
    return hashlib.sha256(b).hexdigest()

def load_glb(b):
    magic, version, total = struct.unpack_from('<4sII', b)
    assert magic == b'glTF' and version == 2 and total == len(b)
    size, kind = struct.unpack_from('<I4s', b, 12)
    assert kind == b'JSON'
    j = json.loads(b[20:20+size])
    n, kind = struct.unpack_from('<I4s', b, 20+size)
    assert kind == b'BIN\0' and 28+size+n == len(b)
    return j, memoryview(b)[28+size:]

def summary(b):
    j, binary = load_glb(b)
    def accessor(i):
        a=j['accessors'][i]; v=j['bufferViews'][a['bufferView']]
        width={5120:1,5121:1,5122:2,5123:2,5125:4,5126:4}[a['componentType']]*{'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        start=v.get('byteOffset',0)+a.get('byteOffset',0)
        stride=v.get('byteStride',width)
        end=start+(a['count']-1)*stride+width
        assert a['count']>0 and v.get('buffer',0)==0 and 'sparse' not in a and end<=len(binary) and end<=v.get('byteOffset',0)+v['byteLength']
        h=hashlib.sha256()
        if stride==width: h.update(binary[start:end])
        else:
            for k in range(a['count']): h.update(binary[start+k*stride:start+k*stride+width])
        return dict(count=a['count'],type=a['type'],component=a['componentType'],normalized=a.get('normalized',False),stride=stride,width=width,minimum=a.get('min'),maximum=a.get('max'),sha256=h.hexdigest())
    meshes=[]
    for i,m in enumerate(j['meshes']):
        primitives=[]
        for p in m['primitives']:
            primitives.append(dict(mode=p.get('mode',4),material=p.get('material'),attributes={k:accessor(v) for k,v in p['attributes'].items()},indices=accessor(p['indices']) if 'indices' in p else None))
        meshes.append(dict(index=i,name=m.get('name'),primitives=primitives))
    nodes=[{k:n[k] for k in ('name','mesh','camera','matrix','translation','rotation','scale','children') if k in n} for n in j['nodes']]
    return dict(sha256=sha(b),bytes=len(b),mesh_count=len(meshes),meshes=meshes,nodes=nodes,materials=[{k:m[k] for k in ('name','pbrMetallicRoughness','doubleSided','alphaMode') if k in m} for m in j.get('materials',[])],scenes=j.get('scenes'),scene=j.get('scene',0))

def main():
    data=Path(sys.argv[1]).read_bytes()
    lines=data.splitlines(keepends=True)
    assert len(lines)==20
    protected=sha(lines[3])
    assert protected=='cebce3295a4f103c4721552fca3fdcc5105b690ecef7c38f40b1396409e5de0d'
    result={'protected_line_sha256':protected}
    for name in ('OLD','DATA'):
        hits=list(re.finditer(rb'\b'+name.encode()+rb'\s*=\s*([\'"])([A-Za-z0-9+/=]+)\1',lines[3]))
        assert len(hits)==1, f'Expected one {name} literal'
        result[name]=summary(base64.b64decode(hits[0][2],validate=True))
    def signature(m):
        return [(p['mode'],p['attributes'],p['indices']) for p in m['primitives']]
    old,new=result['OLD'],result['DATA']
    result['first_five_exact_accessor_match']=[signature(a)==signature(b) for a,b in zip(old['meshes'],new['meshes'][:5])]
    def attr_match(a,b):
        p,q=a['primitives'][0],b['primitives'][0]
        return {k:{'bytes':p['attributes'][k]['sha256']==q['attributes'][k]['sha256'],'metadata':p['attributes'][k]==q['attributes'][k]} for k in p['attributes'] if k in q['attributes']} | {'indices':{'bytes':p['indices']['sha256']==q['indices']['sha256'],'metadata':p['indices']==q['indices']}}
    result['attribute_matches']=[attr_match(a,b) for a,b in zip(old['meshes'],new['meshes'][:5])]
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    # Compact report: all mesh names, first five bounds, exact byte comparisons, node transforms.
    compact={name:{'sha256':result[name]['sha256'],'bytes':result[name]['bytes'],'mesh_count':result[name]['mesh_count'],'names':[m['name'] for m in result[name]['meshes']],'first_five':[{'name':m['name'],'primitives':len(m['primitives']),'vertices':m['primitives'][0]['attributes']['POSITION']['count'],'min':m['primitives'][0]['attributes']['POSITION']['minimum'],'max':m['primitives'][0]['attributes']['POSITION']['maximum'],'indices':m['primitives'][0]['indices']['count']} for m in result[name]['meshes'][:5]],'mesh_nodes':[n for n in result[name]['nodes'] if n.get('mesh',99)<5]} for name in ('OLD','DATA')}
    compact['first_five_exact_accessor_match']=result['first_five_exact_accessor_match']
    compact['attribute_matches']=result['attribute_matches']
    print('GLB_SUMMARY='+json.dumps(compact,ensure_ascii=False,separators=(',',':')))

if __name__=='__main__':
    main()
