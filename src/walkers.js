import * as T from 'three'
import { fieldHeight, mineSite } from './landscape.js'

const tau=Math.PI*2
const up=new T.Vector3(0,1,0)
const axis=new T.Vector3()
const start=new T.Vector3()
const end=new T.Vector3()
const knee=new T.Vector3()
const point=new T.Vector3()

// Blender places each telescoping link's origin at its socket. glTF local Y is the piston axis.
function span(link,from,to) {
  axis.subVectors(to,from)
  link.position.copy(from)
  link.scale.y=axis.length()
  link.quaternion.setFromUnitVectors(up,axis.normalize())
}

export function rig(model) {
  const parts=Object.fromEntries(model.children.map(m=>[m.name,m]))
  const feet=Array.from({length:6},(_,i)=>({
    thigh:parts['Femur'+i], piston:parts['Shin'+i], foot:parts['Foot'+i],
    side:i<3?-1:1, row:i%3-1, phase:(i%2)*.5
  }))
  const arms=Array.from({length:4},(_,i)=>
    Array.from({length:12},(_,j)=>parts['Arm'+i+'_'+j]))

  return (time,speed=0,land=false)=>{
    const stride=time*.93
    const bob=Math.cos(stride*tau*2)*.065
    const scale=model.scale.x
    const yaw=model.rotation.y
    const c=Math.cos(yaw),s=Math.sin(yaw)
    parts.Hull.position.y=2.37+bob
    parts.Hull.rotation.z=Math.sin(tau*stride)*.039

    for(const {thigh,piston,foot,side,row,phase} of feet) {
      const t=(stride+phase)%1
      // Two alternating tripods. During stance the foot moves back at chassis speed.
      const swing=Math.max(0,t-.56)/.44
      const reach=t<.56?.28-t:-.28+.56*T.MathUtils.smootherstep(swing,0,1)
      const x=side*(2.74-.63*Math.abs(row))
      const z=row*2.08+reach*speed/(.93*scale)
      const ground=land?fieldHeight(model.position.x+scale*(x*c+z*s),model.position.z+scale*(z*c-x*s)):0
      const lift=.49*Math.sin(swing*Math.PI)
      const h=land?(ground-model.position.y)/scale:0
      foot.position.set(x,h+lift+.025,z)
      start.set(side*.8,2.12+bob,row*.51)
      knee.set(side*(2.03-.38*Math.abs(row)),2.97+lift*.72+bob+h*.32,row*1.57+reach*.88)
      span(thigh,start,knee)
      span(piston,knee,foot.position)
    }

    arms.forEach((links,i)=>{
      const side=i<2?-1:1,outer=i%2
      const phase=time*1.86+i*1.84
      start.set(.55*side,2.13+bob,.71)
      links.forEach((link,j)=>{
        const t=(j+1)/links.length
        const wave=Math.sin(phase-4.1*t)
        end.set(
          side*(.55+t*(.26+outer*1.45)+.31*Math.sin(t*tau))+.31*t*wave,
          2.13+bob-1.42*Math.sin(t*2.22)+outer*.81*Math.sin(t*2.12)+.45*t*Math.cos(phase-t*4),
          .71+2.68*t+.31*t*Math.sin(phase-1.4*t)
        )
        span(link,start,end)
        start.copy(end)
      })
    })
  }
}

export function patrol(model,index) {
  const animate=rig(model)
  // A small unit crosses the inner service lane. Larger walkers patrol the snow line.
  if(index===0) {
    model.scale.setScalar(.46)
    return time=>{
      const phase=time*.28
      model.position.set(-.27+.29*Math.sin(phase),.12,9.93+3.41*Math.cos(phase))
      model.rotation.y=Math.atan2(.29*Math.cos(phase),-3.41*Math.sin(phase))
      animate(time,Math.hypot(.081*Math.cos(phase),.955*Math.sin(phase)))
    }
  }

  const radius=30.8
  const angle=[0,-1.86,1.82,3.06,.39][index]
  const speed=1.42
  model.scale.setScalar(.92)
  return time=>{
    const a=angle+time*speed/radius
    // Give the outer tripod clearance from the coal machinery on each pass.
    const angleToMine=Math.abs(T.MathUtils.euclideanModulo(a-mineSite.bearing+Math.PI,tau)-Math.PI)
    const lane=radius-1.1*(1-T.MathUtils.smoothstep(angleToMine,.17,.35))
    point.set(Math.sin(a)*lane,0,Math.cos(a)*lane)
    model.position.set(point.x,fieldHeight(point.x,point.z)+.09,point.z)
    model.rotation.y=a+Math.PI/2
    animate(time+index*.4,speed,true)
  }
}

// Keep the articulated meshes as picking targets and draw repeated links together.
// Batches are local to one walker so off-screen walkers can still be culled.
export function batchLimbs(model) {
  const byGeometry=new Map()
  for(const part of model.children) {
    if(!byGeometry.has(part.geometry)) byGeometry.set(part.geometry,[])
    byGeometry.get(part.geometry).push(part)
  }

  const batches=[]
  for(const [geometry,parts] of byGeometry) {
    if(parts.length<2) continue
    const mesh=new T.InstancedMesh(geometry,parts[0].material,parts.length)
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
    mesh.castShadow=mesh.receiveShadow=true
    mesh.raycast=()=>{}
    for(const part of parts) {
      part.visible=false
      part.matrixAutoUpdate=false
    }
    model.add(mesh)
    batches.push({mesh,parts})
  }

  return ()=>{
    for(const {mesh,parts} of batches) {
      for(let i=0;i<parts.length;i++) {
        parts[i].updateMatrix()
        mesh.setMatrixAt(i,parts[i].matrix)
      }
      mesh.instanceMatrix.needsUpdate=true
      mesh.computeBoundingSphere()
    }
  }
}
