import * as T from 'three'

// Layer zero is the normal camera. The sun sees static and moving casters separately.
const fixed=1,moving=2
const movingParts=new Set(['Flywheel','Ram','CoalCart'])

function depthTarget(size) {
  const depthTexture=new T.DepthTexture(size,size,T.UnsignedIntType)
  depthTexture.compareFunction=T.LessEqualCompare
  depthTexture.minFilter=depthTexture.magFilter=T.LinearFilter
  return new T.WebGLRenderTarget(size,size,{depthTexture,format:T.RedFormat})
}

export function shadowBaker(renderer,scene,sun) {
  const shadow=sun.shadow
  const camera=shadow.camera
  const depth=new T.MeshDepthMaterial({side:T.BackSide,colorWrite:false})
  let baked,combined,layout,nextUpdate=0,hasMotion=false

  renderer.shadowMap.enabled=true
  renderer.shadowMap.type=T.PCFShadowMap
  renderer.shadowMap.autoUpdate=false

  renderer.domElement.addEventListener('webglcontextrestored',()=>{layout=null})

  function draw(target,layer) {
    camera.layers.set(layer)
    renderer.setRenderTarget(target)
    renderer.autoClearDepth=layer===fixed
    scene.overrideMaterial=depth
    try {
      renderer.render(scene,camera)
    } finally {
      scene.overrideMaterial=null
      renderer.autoClearDepth=true
      renderer.setRenderTarget(null)
    }
  }

  function bake(root,size) {
    if(baked?.width!==size) {
      baked?.dispose()
      combined?.dispose()
      baked=depthTarget(size)
      combined=depthTarget(size)
      shadow.mapSize.set(size,size)
      shadow.radius=size/1024
    }

    hasMotion=false
    root.traverse(mesh=>{
      if(!mesh.castShadow||!mesh.isMesh) return
      const dynamic=mesh.parent.name==='Walker'||movingParts.has(mesh.name)
      mesh.layers.enable(dynamic?moving:fixed)
      if(dynamic) hasMotion=true
    })

    sun.updateMatrixWorld()
    camera.updateProjectionMatrix()
    shadow.updateMatrices(sun)
    draw(baked,fixed)
    shadow.map=hasMotion?combined:baked
    if(hasMotion) renderer.initRenderTarget(combined)
    layout=root
    nextUpdate=0
  }

  return (root,ms,quality)=>{
    if(root!==layout||baked.width!==quality.size) bake(root,quality.size)
    if(!hasMotion||ms<nextUpdate-1) return

    // Restore the clean static depths on the GPU before drawing the current pose.
    // The main pass still samples one PCF shadow map, including at overlaps.
    renderer.copyTextureToTexture(baked.depthTexture,combined.depthTexture)
    draw(combined,moving)
    nextUpdate=ms+1000/quality.hz
  }
}
