import './style.css'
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
renderer.toneMappingExposure=1.21

const scene=new T.Scene()
const camera=new T.PerspectiveCamera(36,innerWidth/innerHeight,.18,240)
const controls=new OrbitControls(camera,canvas)
const V=T.Vector3
controls.enableDamping=true
controls.maxPolarAngle=1.48
controls.minDistance=4
controls.maxDistance=145
controls.screenSpacePanning=false
const sky=new T.HemisphereLight(0xb4d5ff,0x857b76,1.3)
const sun=new T.DirectionalLight(0xffe2bf,2.55)
sun.position.set(-25,32,-23)
sun.castShadow=true
Object.assign(sun.shadow.camera,{left:-40,right:40,top:40,bottom:-40,near:.5,far:115})
sun.shadow.mapSize.set(2048,2048)
sun.shadow.normalBias=.036
sun.shadow.bias=-.00018
sun.shadow.radius=2
const fire=new T.PointLight(0xff6a19,128,16,1.7)
fire.position.set(0,4.1,0)
scene.add(sun,sky,fire)
scene.background=new T.Color(0x7c97af)
scene.fog=new T.Fog(0x819bb3,37,90)

const flakes=Float32Array.from({length:5400},()=>80*random()-40)
const snowGeometry=new T.BufferGeometry()
snowGeometry.setAttribute('position',new T.BufferAttribute(flakes,3))
const snow=new T.Points(snowGeometry,new T.PointsMaterial({
  size:.103,map:texture('flake'),opacity:.72,transparent:true,depthWrite:false,color:0xe6f4ff
}))
scene.add(snow)

let current, atlas, selected
const gltf=await new GLTFLoader().loadAsync('/district.glb')
const library=prepareModels(gltf)
const town=district(library,false)
const portrait=()=>innerWidth<innerHeight*.88
let isMap=false

function view(model) {
  selected=model
  const panel=$('aside')
  panel.hidden=!selected
  $('#labels').hidden=!!selected
  $('#hover').hidden=true
  controls.reset()
  const aspect=camera.aspect
  const target=controls.target

  if(model) {
    const [name,description,radius]=catalogue[model.name]
    const box=new T.Box3().setFromObject(model)
    const height=box.max.y
    const d=Math.max(height*2.18,radius*4.5,7)*Math.max(1,.79/aspect)
    box.getCenter(target)
    target.y-=portrait()?height*.18:0
    camera.position.copy(target).add(new V(.48,.4,.88).normalize().multiplyScalar(d).applyAxisAngle(new V(0,1,0),model.rotation.y))
    $('aside small').textContent='Архив поселения'
    $('h1').textContent=name
    $('aside p').textContent=description
    $('.steps span').textContent=Object.keys(catalogue).indexOf(model.name)+1+' / 12'
  } else if(isMap) {
    const d=portrait()?Math.max(119,51/aspect):Math.max(73,88/aspect)
    target.set(0,2.4,0)
    camera.position.copy(target).add(new V(0,.785,.62).multiplyScalar(d))
  } else {
    target.set(0,3.6,0)
    camera.position.copy(target).add(new V(3.8,25,38).multiplyScalar(Math.max(1,1.04/aspect)))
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
  $('#labels').replaceChildren()

  if(map) {
    for(const model of current.models) {
      const button=document.createElement('button')
      button.textContent=catalogue[model.name][0]
      button.onclick=()=>view(model)
      model.label=button
      $('#labels').append(button)
    }
  }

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
  sky.intensity=night?.49:1.3
  sun.intensity=night?.61:2.55
  sun.color.set(night?0x749bdf:0xffe2bf)
  scene.background.set(night?0x1b2c46:0x7c97af)
  scene.fog.color.set(night?0x21324a:0x819bb3)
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
  view(current.models.find(m=>m.name===key))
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
  return ray.intersectObjects(current.models,false)[0]?.object
}

canvas.addEventListener('pointerdown',e=>{start=[e.clientX,e.clientY]})
canvas.addEventListener('pointerup',e=>{
  if(start&&e.button===0&&Math.hypot(start[0]-e.clientX,start[1]-e.clientY)<5) view(pick(e))
  start=null
})
canvas.onpointermove=e=>{
  const hit=!e.buttons&&!selected&&!isMap&&e.pointerType==='mouse'&&pick(e)
  const tip=$('#hover')
  tip.hidden=!hit
  canvas.style.cursor=hit?'pointer':''
  if(hit){
    tip.textContent=catalogue[hit.name][0]
    tip.style.left=e.clientX+'px'
    tip.style.top=e.clientY-16+'px'
  }
}
canvas.onpointerleave=()=>$('#hover').hidden=true

window.onresize=()=>{
  renderer.setSize(innerWidth,innerHeight)
  camera.aspect=innerWidth/innerHeight
  camera.updateProjectionMatrix()
}

window.onresize()
window.onhashchange()
$('#wait').hidden=true
let last=0
renderer.setAnimationLoop(ms=>{
  const time=ms*.001,dt=Math.min(time-last,.075)
  last=time
  controls.update()
  $('#needle').style.transform='rotate('+(-controls.getAzimuthalAngle())+'rad)'
  const d=controls.getDistance()
  scene.fog.near=d-(isMap?0:8)
  scene.fog.far=d+(isMap?92:42)
  current.animate(time)
  if(isMap&&!selected) {
    for(const model of current.models) {
      const p=model.position.clone()
      p.z+=catalogue[model.name][2]+.39
      p.project(camera)
      model.label.style.left=(p.x+1)*innerWidth/2+'px'
      model.label.style.top=(1-p.y)*innerHeight/2+'px'
      model.label.hidden=p.z>1||p.z< -1
    }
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
