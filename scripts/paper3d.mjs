/** Three.js helper. Pass your own THREE namespace. The front camera faces -Z.
 * Bind a mesh loaded from GLB at rest. Pin units are the original drawing's pixels.
 */
const clamp=x=>Math.max(0,Math.min(1,x))
const ease=x=>(x=clamp(x),x*x*x*(x*(6*x-15)+10))

// Moving least squares with a local similarity transform. Exact at the anchors.
export function register(x,y,pins){
  let total=0,ax=0,ay=0,bx=0,by=0
  for(const [u,v,r,s] of pins){
    const d=(u-x)**2+(v-y)**2
    if(d<1e-10)return [r,s]
    const w=1/d
    total+=w; ax+=w*u; ay+=w*v; bx+=w*r; by+=w*s
  }
  if(!total)return [x,y]
  ax/=total; ay/=total; bx/=total; by/=total
  let m=0,n=0,b=0
  for(const [u,v,r,s] of pins){
    const w=1/((u-x)**2+(v-y)**2),p=u-ax,q=v-ay
    m+=w*(p*(r-bx)+q*(s-by))
    n+=w*(p*(s-by)-q*(r-bx))
    b+=w*(p*p+q*q)
  }
  if(b<1e-8)return [x+bx-ax,y+by-ay]
  return [bx+(m*(x-ax)-n*(y-ay))/b,by+(n*(x-ax)+m*(y-ay))/b]
}

export function attachPaper(THREE,mesh,{canvas,pins=[],layer=0}){
  const [w,h]=canvas,unit=2/Math.max(w,h)
  mesh.updateWorldMatrix(true,false)
  // The caller fits the model in an orthographic camera with bounds ±w*unit/2, ±h*unit/2.
  const g=mesh.geometry.clone(),src=g.attributes.position
  const uv=new Float32Array(src.count*2),delta=new Float32Array(src.count*3)
  const p=new THREE.Vector3(),q=new THREE.Vector3(),inv=mesh.matrixWorld.clone().invert()
  for(let i=0;i<src.count;i++){
    p.fromBufferAttribute(src,i);q.copy(p).applyMatrix4(mesh.matrixWorld)
    const [x,y]=register(w/2+q.x/unit,h/2-q.y/unit,pins)
    uv[2*i]=x/w; uv[2*i+1]=1-y/h
    q.set((x-w/2)*unit,(h/2-y)*unit,layer*unit+q.z*.003).applyMatrix4(inv)
    q.sub(p).toArray(delta,3*i)
  }
  g.setAttribute('paperUV',new THREE.BufferAttribute(uv,2))
  if(!g.morphTargetsRelative){
    for(let i=0;i<src.count;i++)for(let j=0;j<3;j++)delta[3*i+j]+=src.getComponent(i,j)
  }
  const a=new THREE.BufferAttribute(delta,3);a.name='DoodlePaper'
  const targets=g.morphAttributes.position??=[]
  targets.push(a)
  for(const [key,entries] of Object.entries(g.morphAttributes)){
    if(key==='position')continue
    const prev=g.getAttribute(key)
    if(!prev)throw new Error('Missing morph base: '+key)
    entries.push(g.morphTargetsRelative?new THREE.BufferAttribute(new Float32Array(prev.count*prev.itemSize),prev.itemSize):prev.clone())
  }
  const old=mesh.morphTargetInfluences?.slice()||[]
  mesh.geometry=g;mesh.updateMorphTargets()
  old.forEach((v,i)=>mesh.morphTargetInfluences[i]=v)
  g.computeBoundingSphere()
  return progress=>{mesh.morphTargetInfluences[targets.length-1]=1-ease(progress)}
}

// Attach the prop to a single parent. Local grip offsets rotate with the object.
export function gripPoint(prop,offset){
  return prop.localToWorld(offset.clone())
}

// Two-link elbow with fixed lengths. Move the actor when the prop is out of reach.
export function elbowAt(shoulder,wrist,pole,upper,lower){
  const d=wrist.clone().sub(shoulder),len=d.length()
  if(!len||len>upper+lower||len<Math.abs(upper-lower))return null
  d.divideScalar(len)
  const v=pole.clone().addScaledVector(d,-pole.dot(d))
  if(v.lengthSq()<1e-9)return null
  const a=(upper*upper-lower*lower+len*len)/(2*len)
  return shoulder.clone().addScaledVector(d,a).addScaledVector(v.normalize(),Math.sqrt(Math.max(0,upper*upper-a*a)))
}

// Broad phase only. Positive values are overlap depths, in the scene's units.
export function checkContacts(parts,pairs){
  return pairs.map(([a,b])=>{
    const A=parts[a],B=parts[b]
    const depth=A.radius+B.radius-A.center.distanceTo(B.center)
    return {a,b,depth}
  }).filter(hit=>hit.depth>0)
}
