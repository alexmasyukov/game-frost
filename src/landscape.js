import * as T from 'three'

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
  const size=kind==='grain'?512:128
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
    } else if(kind==='grain') {
      l=.19+random()*.28+noise(x*132,y*132)*.25+noise(x*41,y*41)*.24+noise(x*12,y*12)*.28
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

const grain=texture('grain')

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
  return v + Math.sign(v)*.24*Math.max(0,Math.abs(v)-32)**2
}

export function ground(isMap, footprints) {
  const size=isMap?130:120
  const steps=isMap?126:360
  const geo=new T.PlaneGeometry(size,size,steps,steps).rotateX(-Math.PI/2)
  const pos=geo.attributes.position
  const colors=[]
  const color=new T.Color()

  for(let i=0;i<pos.count;i++) {
    const x=isMap?pos.getX(i):fieldCoordinate(pos.getX(i))
    const z=isMap?pos.getZ(i):fieldCoordinate(pos.getZ(i))
    const r=Math.hypot(x,z)
    const field=isMap?0:T.MathUtils.smoothstep(r,27.5,35)
    const n=noise(x*.69,z*.69)
    const dirt=noise(x*2.31,z*2.31)
    const path=isMap?0:clamp((1.24-road(x,z,r)+n*.54-.27)*1.65)*(1-T.MathUtils.smoothstep(r,27,31))
    const packed=-.048+(n-.45)*.22+(dirt-.53)*.095
    const drifts=isMap?0:.17*(1-path)*noise(x*.37,z*.37)-path*.057
    const y=mix(packed+drifts,field>0?elevation(x,z):0,field)
    let shade=(.64+n*.31+random()*.12)*(1-path*(.4+dirt*.42))

    if(!isMap) {
      shade*=.47+.53*clamp((r-3+n*3)/9)
      shade=mix(shade,.87+.084*noise(x*.077,z*.077),field)
    }

    geo.attributes.uv.setXY(i,x/size+.5,.5-z/size)
    for(const [px,pz,radius] of footprints) {
      const d2=(px-x)**2+(pz-z)**2
      if(d2<radius*radius*3) shade*=.23+.77*clamp((d2/radius**2-.36)*.64)
    }

    pos.setXYZ(i,x,y,z)
    color.setRGB(.68,.81,.92).multiplyScalar(shade)
    colors.push(color.r,color.g,color.b)
  }

  geo.computeVertexNormals()

  if(!isMap) {
    // Low winter sun leaves a cool, soft shadow on the leeward snow.
    const normals=geo.attributes.normal
    for(let i=0;i<pos.count;i++) {
      const field=T.MathUtils.smoothstep(Math.hypot(pos.getX(i),pos.getZ(i)),27,33)
      const slope=normals.getX(i)*.74+normals.getZ(i)*.67
      const shade=field*T.MathUtils.clamp(slope*1.56+.085,-.26,.66)
      colors[3*i]*=1-shade
      colors[3*i+1]*=1-shade*.83
      colors[3*i+2]*=1-shade*.54
    }
  }

  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  const tex=grain.clone()
  tex.repeat.set(17,17)
  tex.needsUpdate=true
  const mat=new T.MeshStandardMaterial({vertexColors:true,map:tex,bumpMap:tex,bumpScale:isMap?.095:.046,roughness:.93})
  if(!isMap) {
    mat.onBeforeCompile=shader=>{
      shader.vertexShader='varying float field;\n'+shader.vertexShader.replace(
        '#include <begin_vertex>', '#include <begin_vertex>\nfield=smoothstep(28.,39.,length(position.xz));')
      shader.fragmentShader='varying float field;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
        diffuseColor.rgb*=mix(texture2D(map,vMapUv).rgb,vec3(.72),.72*field);`)
    }
  }

  const mesh=new T.Mesh(geo,mat)
  mesh.receiveShadow=true
  return mesh
}

// One draw per model. Keep the exported emission and metal masks in vertex attributes.
export function prepareModels(gltf) {
  const library={}
  const material=new T.MeshStandardMaterial({vertexColors:true,roughness:.79})

  material.onBeforeCompile=shader=>{
    shader.uniforms.grain={value:grain}
    shader.vertexShader='attribute vec2 finish; varying vec2 surface; varying vec3 localPos;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\nsurface=finish; localPos=position;')
    shader.fragmentShader='uniform sampler2D grain; varying vec2 surface; varying vec3 localPos;\n'+shader.fragmentShader.replace(
      '#include <color_fragment>',`#include <color_fragment>
      vec2 uvNoise=localPos.xy+localPos.z*vec2(.67,-.71);
      float mottling=texture2D(grain,uvNoise*.34).r;
      float dirt=texture2D(grain,uvNoise*.072).r;
      float graininess=clamp((mottling-.65)*2.+dirt*.87,.16,1.44);
      totalEmissiveRadiance=surface.x*diffuseColor.rgb*vec3(1.,.61,.36)*graininess + surface.y*diffuseColor.rgb*.34;
      diffuseColor.rgb*=graininess*mix(.32,1.,smoothstep(0.,1.23,localPos.y));`
    ).replace('#include <metalnessmap_fragment>',`#include <metalnessmap_fragment>
      metalnessFactor=surface.y;
      roughnessFactor=clamp(.95-.52*surface.y-.22*mottling,.26,.95);`)
  }

  for(const group of gltf.scene.children) {
    const positions=[],normals=[],indices=[],colors=[],finish=[]
    group.traverse(mesh=>{
      if(!mesh.isMesh) return
      const {position,normal}=mesh.geometry.attributes
      const {color,metalness,name}=mesh.material
      const offset=positions.length/3
      const intensity=({fire:2.32,heat:1.67,lamp:1.26})[name] || 0
      for(let i=0;i<position.count;i++){
        positions.push(position.getX(i),position.getY(i),position.getZ(i))
        normals.push(normal.getX(i),normal.getY(i),normal.getZ(i))
        colors.push(color.r,color.g,color.b)
        finish.push(intensity,metalness)
      }
      for(const index of mesh.geometry.index.array) indices.push(index+offset)
    })

    const geometry=new T.BufferGeometry()
    geometry.setIndex(indices)
    for(const [key,values] of Object.entries({position:positions,normal:normals,color:colors,finish})) {
      geometry.setAttribute(key,new T.Float32BufferAttribute(values,key==='finish'?2:3))
    }
    const model=new T.Mesh(geometry,material)
    model.castShadow=model.receiveShadow=true
    model.name=group.name
    library[group.name]=model
  }
  return library
}
