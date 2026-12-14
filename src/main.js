import './style.css'
import {mechanism} from './machinery.js'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {$,icon} from './ui.js'
import {prepareModels,random,texture} from './landscape.js'
import {catalogue,district} from './district.js'

const canvas=$('#world')
const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
renderer.setPixelRatio(Math.min(devicePixelRatio,1.6))
renderer.shadowMap.enabled=true
renderer.shadowMap.type=T.PCFShadowMap
renderer.shadowMap.autoUpdate=false
renderer.toneMapping=T.ACESFilmicToneMapping
renderer.toneMappingExposure=1.01

const scene=new T.Scene()
const camera=new T.PerspectiveCamera(36,innerWidth/innerHeight,.18,240)
const controls=new OrbitControls(camera,canvas)
const V=T.Vector3
controls.enableDamping=true
controls.maxPolarAngle=1.48
controls.minDistance=4
controls.maxDistance=220
controls.screenSpacePanning=false
const fill=new T.DirectionalLight(0x8ab6d7,.52)
fill.position.set(10,7,24)
scene.add(fill)
const sky=new T.HemisphereLight(0x96bcd8,0x3c566a,1.04)
const sun=new T.DirectionalLight(0xafd9ef,2.14)
sun.position.set(32,26,-21)
sun.castShadow=true
Object.assign(sun.shadow.camera,{left:-40,right:40,top:40,bottom:-40,near:.5,far:115})
sun.shadow.mapSize.set(2048,2048)
sun.shadow.normalBias=.036
sun.shadow.bias=-.00018
sun.shadow.radius=2
const fire=new T.PointLight(0xff5829,32,12,1.7)
fire.position.set(0,4.1,0)
const rim=new T.PointLight(0x75cef6,1730,55,1.63)
rim.position.set(30,17,-17)
scene.add(sun,sky,fire,rim)
scene.background=new T.Color(0x435e75)
scene.fog=new T.Fog(0x4c6d85,37,90)

const flakes=Float32Array.from({length:13050},()=>80*random()-40)
const snowGeometry=new T.BufferGeometry()
snowGeometry.setAttribute('position',new T.BufferAttribute(flakes,3))
const snow=new T.Points(snowGeometry,new T.PointsMaterial({
  size:.154,map:texture('flake'),opacity:.87,transparent:true,depthWrite:false,color:0xe6f4ff
}))
scene.add(snow)

let current, atlas, selected, inspection, animateInspection
const loader=new GLTFLoader()
const library=await loader.loadAsync('/overview.glb').then(prepareModels).catch(error=>{
  $('#wait').textContent='Не удалось загрузить модели. Обновите страницу.'
  throw error
})
let detailed,detailRequest

// Switch geometry only, retaining the pose of every joint and the selected object.
function updateDetail(distance) {
  if(!selected&&distance>65&&!detailRequest) return
  if(!detailRequest) {
    detailRequest=loader.loadAsync('/district.glb').then(gltf=>{
      detailed=prepareModels(gltf)
      renderer.shadowMap.needsUpdate=true
    }).catch(error=>{
      console.error('Не удалось загрузить детальные модели',error)
      $('#wait').textContent='Не удалось загрузить детальные модели. Обновите страницу.'
      $('#wait').hidden=false
    })
  }

  if(!detailed) return
  for(const model of selected?[inspection]:current.models) {
    const threshold=model.userData.near?34:31
    const near=!!selected||camera.position.distanceToSquared(model.position)<threshold**2
    if(model.userData.near===near) continue
    model.userData.near=near
    const source=(near?detailed:library)[model.name]
    if(model.isMesh) model.geometry=source.geometry
    else source.children.forEach((joint,i)=>model.children[i].geometry=joint.geometry)
  }
}

const floor=new T.Mesh(new T.PlaneGeometry(160,160),new T.MeshStandardMaterial({color:0x8696a1}))
floor.rotation.x=-Math.PI/2
floor.position.y=-.015
floor.receiveShadow=true
const studio=new T.Group()
studio.add(floor)
const town=district(library,false)
const portrait=()=>innerWidth<innerHeight*.88
let isMap=false

function view(model) {
  selected=model
  animateInspection=null
  fill.intensity=(night?.21:.52)*(selected?2.5:1)
  current.group.visible=!selected
  if(inspection) studio.remove(inspection)
  scene.remove(studio)
  rim.visible=!selected&&!isMap
  const insideMine=model?.name==='Mine'
  fire.visible=selected?insideMine||model.name==='Furnace':!isMap
  fire.intensity=insideMine?15:32
  if(insideMine) fire.position.set(0,3.4,1.86)
  else fire.position.set(0,4.1,0)
  renderer.shadowMap.needsUpdate=true
  const panel=$('aside')
  panel.hidden=!selected
  controls.reset()
  const aspect=camera.aspect
  const target=controls.target

  if(model) {
    const [name,description,radius]=catalogue[model.name]
    inspection=library[model.name].clone()
    animateInspection=mechanism(inspection)
    studio.add(inspection)
    scene.add(studio)
    const box=new T.Box3().setFromObject(inspection)
    const height=box.max.y
    const d=Math.max(height*2.18,radius*4.5,7)*Math.max(1,.79/aspect)
    box.getCenter(target)
    target.y-=portrait()?height*.28:0
    camera.position.copy(target).add(new V(.48,.4,.88).normalize().multiplyScalar(d))
    $('aside small').textContent='Архив поселения'
    $('h1').textContent=name
    $('aside p').textContent=description
    $('.steps span').textContent=Object.keys(catalogue).indexOf(model.name)+1+' / '+Object.keys(catalogue).length
  } else if(isMap) {
    const d=portrait()?Math.max(135,90/aspect):Math.max(98,139/aspect)
    target.set(0,2.4,0)
    camera.position.copy(target).add(new V(0,.785,.62).multiplyScalar(d))
  } else {
    target.set(0,2.3,0)
    camera.position.copy(target).add(new V(2.2,63,45).multiplyScalar(Math.max(1,1.04/aspect)))
  }
  controls.update()
}

function mode(map) {
  isMap=map
  if(current) scene.remove(current.group)
  if(map&&!atlas) atlas=district(library,true,portrait())
  current=map?atlas:town
  scene.add(current.group)
  fire.visible=!map
  $('#town').setAttribute('aria-pressed',!map)
  $('#atlas').setAttribute('aria-pressed',map)
  view()
  renderer.shadowMap.needsUpdate=true
}

function navigate(map) {
  location.hash=map?'objects':'town'
  if(map===isMap) view()
}

window.onhashchange=()=>mode(location.hash==='#objects')
$('#town').onclick=()=>navigate(false)
$('#atlas').onclick=()=>navigate(true)
$('#reset').onclick=$('#close').onclick=()=>view()
$('#snow').onclick=()=>$('#snow').setAttribute('aria-pressed',snow.visible=!snow.visible)
$('#full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
document.onfullscreenchange=()=>$('#full').innerHTML=icon(document.fullscreenElement?'exit':'full')
let night=false
$('#sun').onclick=()=>{
  night=!night
  $('#sun').innerHTML=icon(night?'moon':'sun')
  rim.intensity=night?560:1730
  fill.intensity=(night?.21:.52)*(selected?2.5:1)
  sky.intensity=night?.5:1.04
  sun.intensity=night?.61:2.14
  sun.color.set(night?0x749bdf:0xafd9ef)
  scene.background.set(night?0x1b2c46:0x435e75)
  scene.fog.color.set(night?0x21324a:0x4c6d85)
}

function zoom(factor) {
  camera.position.sub(controls.target).multiplyScalar(factor).add(controls.target)
  controls.update()
}

$('#plus').onclick=()=>zoom(.8)
$('#minus').onclick=()=>zoom(1.25)
function step(dir) {
  const keys=Object.keys(catalogue)
  const key=keys[(keys.indexOf(selected.name)+dir+keys.length)%keys.length]
  view(library[key])
}

$('#prev').onclick=()=>step(-1)
$('#next').onclick=()=>step(1)
window.onkeydown=e=>{
  if(e.key==='Escape')view()
  if(selected&&e.key==='ArrowRight')step(1)
  if(selected&&e.key==='ArrowLeft')step(-1)
}

const ray=new T.Raycaster()
let start
function pick(e) {
  ray.setFromCamera({x:2*e.clientX/innerWidth-1,y:1-2*e.clientY/innerHeight},camera)
  const hit=ray.intersectObjects(current.models,true)[0]?.object
  return hit?.parent===current.group?hit:hit?.parent
}

canvas.addEventListener('pointerdown',e=>{start=[e.clientX,e.clientY]})
canvas.addEventListener('pointerup',e=>{
  if(!selected&&start&&e.button===0&&Math.hypot(start[0]-e.clientX,start[1]-e.clientY)<5) view(pick(e))
  start=null
})
canvas.onpointermove=e=>{
  const hit=!e.buttons&&!selected&&e.pointerType==='mouse'&&pick(e)
  canvas.style.cursor=hit?'pointer':''
}

window.onresize=()=>{
  renderer.setSize(innerWidth,innerHeight)
  const reflow=portrait()!==(camera.aspect<.88)
  camera.aspect=innerWidth/innerHeight
  camera.updateProjectionMatrix()
  if(reflow&&current) {
    if(atlas) {
      scene.remove(atlas.group)
      atlas.dispose()
      atlas=null
    }
    mode(isMap)
  }
}

window.onresize()
window.onhashchange()
$('#wait').hidden=true
let last=0
renderer.setAnimationLoop(ms=>{
  const time=ms*.001,dt=Math.min(time-last,.075)
  last=time
  // Clear the near rim at long range. Low camera angles remain available in town.
  const onRim=!isMap&&!selected?T.MathUtils.smoothstep(controls.getDistance(),35,60):0
  controls.maxPolarAngle=T.MathUtils.lerp(1.48,1.01,onRim)
  controls.update()
  $('#needle').style.transform='rotate('+(-controls.getAzimuthalAngle())+'rad)'
  const d=controls.getDistance()
  updateDetail(d)
  scene.fog.near=d-(isMap||selected?0:13)
  scene.fog.far=d+(selected?22:isMap?92:58)
  if(!selected) current.animate(time)
  else if(animateInspection) animateInspection(time)
  if((!selected||animateInspection)&&Math.floor(time*20)!==Math.floor((time-dt)*20)) {
    renderer.shadowMap.needsUpdate=true
  }
  if(snow.visible){
    for(let i=0;i<flakes.length;i+=3){
      flakes[i]+=(.91+Math.sin(i+time)*.49)*dt
      flakes[i+1]-=(1.45+Math.sin(i)*.64)*dt
      if(flakes[i+1]<0)flakes[i+1]+=40
      if(flakes[i]>40)flakes[i]-=80
    }
    snowGeometry.attributes.position.needsUpdate=true
  }
  renderer.render(scene,camera)
})
