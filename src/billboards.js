import * as T from 'three'

// Every particle in a batch shares its texture and blend mode. The camera-facing
// quad is expanded in view space, so only the centre, size, angle and tint vary.
export function billboards(group,particles,map,additive=false) {
  const geometry=new T.InstancedBufferGeometry().copy(new T.PlaneGeometry())
  geometry.instanceCount=particles.length

  function attribute(name,size) {
    const data=new T.InstancedBufferAttribute(new Float32Array(particles.length*size),size)
    data.setUsage(T.DynamicDrawUsage)
    geometry.setAttribute(name,data)
    return data
  }

  const centre=attribute('centre',3)
  const shape=attribute('shape',3)
  const tint=attribute('color',4)
  const material=new T.MeshBasicMaterial({
    map,transparent:true,depthWrite:false,vertexColors:true,fog:!additive,
    blending:additive?T.AdditiveBlending:T.NormalBlending
  })

  material.onBeforeCompile=shader=>{
    shader.vertexShader='attribute vec3 centre, shape;\n'+shader.vertexShader.replace(
      '#include <project_vertex>',`
        vec4 mvPosition=modelViewMatrix*vec4(centre,1.);
        float c=cos(shape.z),s=sin(shape.z);
        mvPosition.xy+=mat2(c,s,-s,c)*(position.xy*shape.xy);
        gl_Position=projectionMatrix*mvPosition;
      `)
  }

  const mesh=new T.Mesh(geometry,material)
  mesh.frustumCulled=false
  mesh.renderOrder=additive?1:2
  group.add(mesh)
  const direction=new T.Vector3()

  return camera=>{
    if(!additive&&camera) {
      camera.getWorldDirection(direction)
      for(const p of particles) p.depth=p.position.dot(direction)
      particles.sort((a,b)=>b.depth-a.depth)
    }

    for(let i=0;i<particles.length;i++) {
      const {position,width,height,angle,color,opacity}=particles[i]
      centre.setXYZ(i,position.x,position.y,position.z)
      shape.setXYZ(i,width,height,angle)
      tint.setXYZW(i,color.r,color.g,color.b,opacity)
    }

    centre.needsUpdate=shape.needsUpdate=tint.needsUpdate=true
  }
}
