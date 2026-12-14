import * as T from 'three'

let seed = 7381
export const random = () => ((seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296)
const mix = T.MathUtils.lerp
const clamp = v => Math.min(1, Math.max(0,v))
const tau = Math.PI*2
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

function elevation(x,z) {
  const r=Math.hypot(x,z)
  const ridge=Math.max(0,r-27+noise(x*.12,z*.12)*6-3)
  const hill=.26+noise(x*.059,z*.059)*.85+.24*noise(x*.29,z*.29)
  return Math.min(21,ridge)*hill+Math.min(1,ridge/8)*(noise(x*.91,z*.91)-.44)*3
}

export function ground(isMap, footprints) {
  const size=isMap?130:120
  const steps=isMap?126:360
  const geo=new T.PlaneGeometry(size,size,steps,steps).rotateX(-Math.PI/2)
  const pos=geo.attributes.position
  const colors=[]
  const color=new T.Color()

  for(let i=0;i<pos.count;i++) {
    const x=pos.getX(i),z=pos.getZ(i),r=Math.hypot(x,z)
    const n=noise(x*.69,z*.69)
    const dirt=noise(x*2.31,z*2.31)
    const path=isMap?0:clamp((1.24-road(x,z,r)+n*.54-.27)*1.65)
    const hills=isMap?0:elevation(x,z)
    let y=-.048+(n-.45)*.22+(dirt-.53)*.095+hills
    y+=isMap?0:.17*(1-path)*noise(x*.37,z*.37)-path*.057
    let shade=(.64+n*.31+random()*.12)*(1-path*(.4+dirt*.42))

    if(!isMap) shade*=.47+.53*clamp((r-3+n*3)/9)

    for(const [px,pz,radius] of footprints) {
      const d2=(px-x)**2+(pz-z)**2
      if(d2<radius*radius*3) shade*=.23+.77*clamp((d2/radius**2-.36)*.64)
    }

    pos.setY(i,y)
    color.setRGB(.68,.81,.92).multiplyScalar(shade)
    colors.push(color.r,color.g,color.b)
  }

  geo.computeVertexNormals()
  const normals=geo.attributes.normal

  for(let i=0;i<pos.count;i++) {
    if(pos.getY(i)<.41) continue
    const factor=.073+.93*clamp((normals.getY(i)-.45+random()*.16)*3.1)
    for(let k=0;k<3;k++) colors[3*i+k]*=factor
  }

  geo.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  const tex=grain.clone()
  tex.repeat.set(17,17)
  tex.needsUpdate=true
  const mat=new T.MeshStandardMaterial({vertexColors:true,map:tex,bumpMap:tex,bumpScale:.095,roughness:.93})
  const mesh=new T.Mesh(geo,mat)
  mesh.receiveShadow=true
  return mesh
}

export function cliffs() {
  const count=780
  const rock=new T.IcosahedronGeometry(1,4)
  const positions=rock.attributes.position
  const colors=[]

  for(let i=0;i<positions.count;i++) {
    const x=positions.getX(i),y=positions.getY(i),z=positions.getZ(i)
    const scale=.63+noise(x*5+z,y*3)*.55+noise(x*15,y*12+z)*.21
    positions.setXYZ(i,x*scale+.21*y,y*scale,z*scale)
    const c=y+noise(x*7,z*9)*.61>.92?.83:.037+noise(x*4,y*5)*.14
    colors.push(c*.71,c*.85,c)
  }

  rock.setAttribute('color',new T.Float32BufferAttribute(colors,3))
  rock.computeVertexNormals()
  const stone=new T.MeshStandardMaterial({vertexColors:true})
  stone.onBeforeCompile=shader=>{
    shader.uniforms.grain={value:grain}
    shader.vertexShader='varying vec3 rockFace;\n'+shader.vertexShader.replace(
      '#include <begin_vertex>','#include <begin_vertex>\nrockFace=(instanceMatrix*vec4(position,1.)).xyz;')
    shader.fragmentShader='uniform sampler2D grain; varying vec3 rockFace;\n'+shader.fragmentShader.replace(
      '#include <color_fragment>',`#include <color_fragment>
      vec2 slope=vec2(rockFace.x+.63*rockFace.z,rockFace.y+.27*rockFace.x);
      float gravel=texture2D(grain,slope*.26).r;
      float strata=texture2D(grain,slope*vec2(.034,.24)).r;
      diffuseColor.rgb*=clamp((gravel+strata-1.)*1.4,.16,1.23);`)
  }
  const mesh=new T.InstancedMesh(rock,stone,count)
  const obj=new T.Object3D()

  for(let i=0;i<count;i++) {
    const angle=random()*tau,r=22+random()*21
    const size=(.2+random()**2*3.74)*clamp((r-21)/9)
    const x=Math.sin(angle)*r,z=Math.cos(angle)*r
    obj.position.set(x,elevation(x,z)-size*.39,z)
    obj.scale.set(size,size*(1.2+random()*2.61),size*.77)
    obj.rotation.set(random()*.44,angle+random()*.72,random()*.42)
    obj.updateMatrix()
    mesh.setMatrixAt(i,obj.matrix)
  }

  mesh.castShadow=mesh.receiveShadow=true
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
