import * as T from 'three'
import { furnaceMaterial } from './furnace.js'

let seed = 7381
export const random = () => ((seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296)
const mix = T.MathUtils.lerp
const clamp = v => Math.min(1, Math.max(0,v))
const grid = Float32Array.from({length:65536},random)
const at = (x,y)=>grid[(x&255)+((y&255)<<8)]

function noise(x,y) {
  const u=Math.floor(x), v=Math.floor(y)
  let a=x-u, b=y-v
  a*=a*(3-2*a)
  b*=b*(3-2*b)
  return mix(mix(at(u,v),at(u+1,v),a),mix(at(u,v+1),at(u+1,v+1),a),b)
}

export function texture(kind) {
  const size=128
  const bytes=new Uint8Array(size*size*4)

  for (let i=0;i<bytes.length;i+=4) {
    const x=(i/4%size)/size,y=Math.floor(i/4/size)/size
    const d=2*Math.hypot(x-.5,y-.5)
    let alpha=1, l=1

    if(kind==='smoke') {
      const n=noise(x*8,y*8)*.56+noise(x*18,y*18)*.31+noise(x*44,y*44)*.13
      alpha=clamp((1-d)*1.8+n*1.6-1.13)
      l=.52+n*.6
    } else if(kind==='glow') {
      alpha=clamp(1-d)**3*.53+clamp(1-d*3)**3*.47
    } else {
      alpha=clamp((1-d)*2)
    }

    bytes[i]=bytes[i+1]=bytes[i+2]=Math.min(255,255*l)
    bytes[i+3]=255*alpha
  }

  const t=new T.DataTexture(bytes,size,size)
  t.wrapS=t.wrapT=T.RepeatWrapping
  t.generateMipmaps=true
  t.magFilter=T.LinearFilter
  t.minFilter=T.LinearMipMapLinearFilter
  t.needsUpdate=true
  return t
}

// The gallery faces the centre. Its level apron and the notch share one local frame.
export const mineSite={bearing:2.01,radius:38.9}
const east=Math.sin(mineSite.bearing),north=Math.cos(mineSite.bearing)

function miningApron(x,z) {
  const across=Math.abs(x*north-z*east)
  const along=x*east+z*north
  return (1-T.MathUtils.smoothstep(across,8,11))*T.MathUtils.smoothstep(along,27,32)
}

export function fieldHeight(x,z) {
  const field=T.MathUtils.smoothstep(Math.hypot(x,z),27.5,35)
  return field*elevation(x,z)*(1-miningApron(x,z))
}

// A broken tree line keeps the snowfields open along the main paths.
export function forest(library) {
  const trees={Deadwood:[],Windthrow:[],Snag:[]}
  const patch=new T.Group()
  const transform=new T.Object3D()

  for(const [bearing,count] of [[-1.62,8],[-2.34,4],[2.48,4],[1.38,4],[.49,5],[-.67,3]]) {
    for(let j=0;j<count;j++) {
      const a=bearing+(j/count-.5)*.43+random()*.033
      const r=34.4+random()*3.72
      const x=Math.sin(a)*r,z=Math.cos(a)*r
      const type=random()<.35?'Snag':random()<.66?'Deadwood':'Windthrow'
      const scale=.52+random()*.44
      transform.position.set(x,fieldHeight(x,z)-.05,z)
      transform.rotation.set(random()*.18-.09,random()*Math.PI*2,random()*.24-.12)
      transform.scale.set(scale,scale*(.85+random()*.32),scale)
      transform.updateMatrix()
      trees[type].push(transform.matrix.clone())
    }
  }

  for(const [name,matrices] of Object.entries(trees)) {
    const {geometry,material}=library[name]
    const batch=new T.InstancedMesh(geometry,material,matrices.length)
    matrices.forEach((m,i)=>batch.setMatrixAt(i,m))
    batch.name=name
    batch.castShadow=batch.receiveShadow=true
    patch.add(batch)
  }

  return patch
}

// A single fractured escarpment. Shared ring profiles keep the shelves connected.
export function basin() {
  const geo=new T.BufferGeometry()
  const positions=[],colors=[],indices=[]
  const n=544
  const tint=new T.Color()
  const dark=new T.Color(0x152738),blue=new T.Color(0x6d94af),ice=new T.Color(0xa6c2d0)
  const profile=[
    [-4,-5],[-2,-.1],[0,.045],[1.9,.16],[2.35,.28],
    [2.12,.34],[3.6,.36],[4.4,.52],[4.17,.71],[5.24,.77],
    [4.3,.92],[5.4,1],[7.8,1.02],[11,1.01],[15,1],[19,.96]
  ]

  const shelves=[]
  for(let i=0;i<profile.length;i++){
    const [r,h]=profile[i]
    shelves.push([r,h,i])
    if(i===profile.length-1) break
    const [nr,nh]=profile[i+1]
    const slices=i>10?2:3
    for(let j=1;j<slices;j++) {
      shelves.push([mix(r,nr,j/slices),mix(h,nh,j/slices),i+j/slices])
    }
  }
  const sediment=new T.Color(0x393137)

  for(let i=0;i<n;i++) {
    const a=i/n*Math.PI*2
    const x=Math.sin(a),z=Math.cos(a)
    const channel=noise(7*x+5,7*z)
    const fluting=noise(34*x,34*z)
    const toe=38.7+2.3*Math.cos(5*a)+3*channel+1.35*fluting
    const h=14+8*noise(3*x,3*z)+4*channel+3*fluting
    const fracture=(fluting-.53)*3
    const lean=(channel-.5)*.11

    for(let j=0;j<shelves.length;j++) {
      const [offset,t,level]=shelves[j]
      const cracks=noise(64*x+level*.2,64*z-level*.22)
      const angle=a+lean*Math.max(0,t)+.004*(random()-.5)
      const portal=1-T.MathUtils.smoothstep(Math.abs(angle-mineSite.bearing),.074,.138)
      const cut=portal*(1-T.MathUtils.smoothstep(t,.19,.41))
      const raw=toe+offset+fracture*.77+.89*cracks+.34*random()
      const r=mix(Math.max(raw,mineSite.radius*miningApron(x*39,z*39)),mineSite.radius+3.5,cut)
      const plateau=T.MathUtils.smoothstep(level,11,15)
      const y=mix((t<0?t:h*t)+channel*.7+cracks*.67+random()*.38,18,plateau)
      positions.push(r*Math.sin(angle),y,r*Math.cos(angle))
      const striation=.32*channel+.29*random()+.42*fluting
      tint.copy(dark).lerp(blue,striation)
      const edge=level===6||level===9||level===2
      if(level>=11||edge) tint.lerp(ice,(level>=11?.69:.22)+random()*.16)
      tint.multiplyScalar((.47+.96*(x*.5+.5))*(.49+.61*fluting))
      const grime=1-T.MathUtils.smoothstep(y,2,6.5+fracture+cracks*3.4)
      tint.lerp(sediment,grime*(.5+.37*cracks)).multiplyScalar(1-.36*grime)
      tint.lerp(ice,plateau)
      colors.push(tint.r,tint.g,tint.b)
      if(j===0)continue
      const k=i*shelves.length+j,l=((i+1)%n)*shelves.length+j
      indices.push(k-1,k,l-1,l-1,k,l)
    }
  }

  geo.setAttribute('position',new T.Float32BufferAttribute(positions,3))
  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  const mat=new T.MeshStandardMaterial({vertexColors:true,flatShading:true,roughness:.76,emissive:0x0a1724,side:T.DoubleSide})
  const wall=new T.Mesh(geo,mat)
  wall.name='Ice wall'
  wall.receiveShadow=true
  return wall
}

// Match the packed snow to the radial boiler mains and tram tracks.
function road(x,z,r) {
  const spoke = Math.abs(Math.sin(Math.atan2(z,x)*4))*r/4
  return Math.min(spoke,Math.abs(r-6),Math.abs(r-15),Math.abs(r-24.5))
}

// Broad rises with level gaps between them. Keep the building plots flat.
function elevation(x,z) {
  const roll = (cx,cz,rx,rz) => Math.exp(-(((x-cx)/rx)**2 + ((z-cz)/rz)**2))

  return 4.65*roll(-24,-28,11,8.5)
    + 2.9*roll(-51,-8,13,9)
    + 4.15*roll(9,-44,14,10)
    + 4.8*roll(30,-22,10,9)
    + 3.25*roll(49,15,10,16)
    + 4.15*roll(-33,22,15,10)
    + 4.7*roll(15,38,17,11)
    + 5.1*roll(-62,-46,15,10)
    + 4.3*roll(63,-21,15,10)
    + 4.6*roll(-5,-74,18,12)
    + 3.6*(noise(x*.044+8,z*.044+3)-.48)
    + 5.8*(noise(x*.019+14,z*.019+4)-.49)
    + .38*noise(x*.12,z*.12)
}

// Concentrate vertices around the settlement and extend the snow beyond the fog.
function fieldCoordinate(v) {
  return v + Math.sign(v)*.48*Math.max(0,Math.abs(v)-38)**2
}

export function ground(isMap, footprints) {
  const size=isMap?112:102
  const steps=isMap?66:222
  const geo=new T.PlaneGeometry(size,size,steps,steps).rotateX(-Math.PI/2)
  const pos=geo.attributes.position
  const colors=[]
  const color=new T.Color()
  const mud=new T.Color(0x433b36)

  for(let i=0;i<pos.count;i++) {
    const x=fieldCoordinate(pos.getX(i))
    const z=fieldCoordinate(pos.getZ(i))
    const r=Math.hypot(x,z)
    const field=isMap?0:T.MathUtils.smoothstep(r,27.5,35)
    const n=noise(x*.69,z*.69)
    const dirt=noise(x*2.31,z*2.31)
    const path=isMap?0:clamp((1.24-road(x,z,r)+n*.54-.27)*1.65)*(1-T.MathUtils.smoothstep(r,27,31))
    const packed=-.048+(n-.45)*.14+(dirt-.53)*.061
    const drifts=isMap?0:.17*(1-path)*noise(x*.37,z*.37)-path*.057
    const snowline=isMap?0:T.MathUtils.smoothstep(r,46,56)
    const y=mix(mix(packed+drifts,0,field)+(isMap?0:fieldHeight(x,z)),18.2,snowline)
    let shade=(.64+n*.14+random()*.04)*(1-path*(.4+dirt*.42))

    if(!isMap) {
      shade*=.47+.53*clamp((r-3+n*3)/9)
      shade=mix(shade,.68+.14*noise(x*.19,z*.19),field)
      // Occlusion from the western rim and an opening in the east.
      shade*=.24+.81*T.MathUtils.smoothstep(x-z*.28+noise(x*.1,z*.1)*8,-24,28)
      shade=mix(shade*(1-.61*T.MathUtils.smoothstep(r,34,43)),.66,snowline)
      shade*=1-miningApron(x,z)*(.42+.39*dirt)
    }

    for(const [px,pz,radius] of footprints) {
      const d2=(px-x)**2+(pz-z)**2
      if(d2<radius*radius*3) shade*=.23+.77*clamp((d2/radius**2-.36)*.64)
    }

    pos.setXYZ(i,x,y,z)
    color.setRGB(.53,.72,.85).multiplyScalar(shade)
    if(!isMap) {
      const slush=noise(x*.47,z*.47)*.5+noise(x*.15,z*.15)*.31+dirt*.19
      const debris=T.MathUtils.smoothstep(r+slush*6,34,43)*(1-snowline)
      const coal=miningApron(x,z)*(1-snowline)
      const stain=clamp((debris*.88+coal*.61+path*.85+.18*(1-field))*(.22+slush*.83))
      color.lerp(mud,stain*.86).multiplyScalar(1-stain*.28)
    }
    colors.push(color.r,color.g,color.b)
  }

  geo.computeVertexNormals()

  if(!isMap) {
    // Low winter sun leaves a cool, soft shadow on the leeward snow.
    const normals=geo.attributes.normal
    for(let i=0;i<pos.count;i++) {
      const field=T.MathUtils.smoothstep(Math.hypot(pos.getX(i),pos.getZ(i)),27,33)
      const slope=-normals.getX(i)*.74+normals.getZ(i)*.67
      const shade=field*T.MathUtils.clamp(slope*1.56+.085,-.26,.66)
      colors[3*i]*=1-shade
      colors[3*i+1]*=1-shade*.83
      colors[3*i+2]*=1-shade*.54
    }
  }

  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  const mat=new T.MeshStandardMaterial({vertexColors:true,roughness:.97,flatShading:true})
  const mesh=new T.Mesh(geo,mat)
  mesh.receiveShadow=true
  return mesh
}

// One draw per model. Keep the exported emission and metal masks in vertex attributes.
export function prepareModels(gltf) {
  const library={}
  const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.79,flatShading:true})

  material.onBeforeCompile=shader=>{
    shader.vertexShader='attribute vec2 finish; varying vec2 surface; varying vec3 localPos;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\nsurface=finish; localPos=position;')
    shader.fragmentShader='varying vec2 surface; varying vec3 localPos;\n'+shader.fragmentShader.replace(
      '#include <color_fragment>',`#include <color_fragment>
      totalEmissiveRadiance=surface.x*diffuseColor.rgb*vec3(1.,.69,.41)+surface.y*diffuseColor.rgb*.28;
      diffuseColor.rgb*=mix(.39,1.,smoothstep(0.,1.21,localPos.y));`
    ).replace('#include <metalnessmap_fragment>',`#include <metalnessmap_fragment>
      metalnessFactor=surface.y;
      roughnessFactor=.91-.69*surface.y;`)
  }

  function prepareMesh(group) {
    const positions=[],normals=[],indices=[],colors=[],finish=[]
    const morphs=new Map()
    group.traverse(mesh=>{
      if(!mesh.isMesh) return
      const {position,normal}=mesh.geometry.attributes
      const {color,metalness,name}=mesh.material
      const offset=positions.length/3
      const intensity=({fire:1.13,heat:2.57,lamp:.68,boiler:1.13,core:2.57,kiln:1})[name] || 0
      for(let i=0;i<position.count;i++){
        positions.push(position.getX(i),position.getY(i),position.getZ(i))
        normals.push(normal.getX(i),normal.getY(i),normal.getZ(i))
        const n=normal.getX(i)*17+normal.getY(i)*31+normal.getZ(i)*73
        const plane=normal.getX(i)*position.getX(i)+normal.getY(i)*position.getY(i)+normal.getZ(i)*position.getZ(i)
        const tone=.96+.085*Math.sin(n+plane*38)
        colors.push(color.r*tone,color.g*tone,color.b*tone)
        finish.push(intensity,metalness)
      }
      // Keep the Blender shape keys aligned with the merged material primitives.
      for(const [name,key] of Object.entries(mesh.morphTargetDictionary??{})) {
        const delta=mesh.geometry.morphAttributes.position[key]
        if(!morphs.has(name)) morphs.set(name,[])
        const values=morphs.get(name)
        for(let i=0;i<delta.count;i++) values.push(delta.getX(i),delta.getY(i),delta.getZ(i))
      }
      for(const index of mesh.geometry.index.array) indices.push(index+offset)
    })

    const geometry=new T.BufferGeometry()
    geometry.setIndex(indices)
    for(const [key,values] of Object.entries({position:positions,normal:normals,color:colors,finish})) {
      geometry.setAttribute(key,new T.Float32BufferAttribute(values,key==='finish'?2:3))
    }
    if(morphs.size) {
      geometry.morphTargetsRelative=true
      geometry.morphAttributes.position=Array.from(morphs,([name,values])=>{
        const attr=new T.Float32BufferAttribute(values,3)
        attr.name=name
        return attr
      })
    }
    const model=new T.Mesh(geometry,group.name==='Furnace'?furnaceMaterial(material):material)
    model.castShadow=model.receiveShadow=true
    model.name=group.name
    return model
  }

  for(const group of gltf.scene.children) {
    if(!['Walker','Mine','Extractor','Foundry','Hothouse'].includes(group.name)) {
      library[group.name]=prepareMesh(group)
      continue
    }

    const assembly=new T.Group()
    assembly.name=group.name
    const prototypes=new Map()

    for(const joint of group.children) {
      const key=joint.name.startsWith('Arm')&&joint.name.endsWith('_11')?'Claw':joint.name.replace(/[0-9_]/g,'')
      if(!prototypes.has(key)) prototypes.set(key,prepareMesh(joint))
      const part=prototypes.get(key).clone()
      part.name=joint.name
      part.position.copy(joint.position)
      part.quaternion.copy(joint.quaternion)
      part.scale.copy(joint.scale)
      assembly.add(part)
    }

    library[group.name]=assembly
  }
  return library
}
