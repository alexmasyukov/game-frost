import './style.css'
import {shadowBaker} from './shadows.js'
import {mechanism} from './machinery.js'
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
import {OrbitControls} from 'three/addons/controls/OrbitControls.js'
import {$,icon,settingsMenu} from './ui.js'
import {precipitation} from './weather.js'
import {prepareModels} from './landscape.js'
import {catalogue,district,furnacePreview} from './district.js'

const canvas=$('#world')
const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance'})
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
sun.shadow.normalBias=.036
sun.shadow.bias=-.00018
const updateShadows=shadowBaker(renderer,scene,sun)
const fire=new T.PointLight(0xff5829,32,12,1.7)
fire.position.set(0,4.1,0)
const rim=new T.PointLight(0x75cef6,1730,55,1.63)
rim.position.set(30,17,-17)
scene.add(sun,sky,fire,rim)
scene.background=new T.Color(0x435e75)
scene.fog=new T.Fog(0x4c6d85,37,90)

const presets={
  high:    {pixelRatio:1.6,size:2048,hz:15,flakes:4350},
  balanced:{pixelRatio:1.3,size:1536,hz:15,flakes:2800},
  eco:     {pixelRatio:1,  size:1024,hz:10,flakes:1500}
}

const snow=precipitation(scene,presets.high.flakes)
let weather,quality
let dirty=true
let activeUntil=0

settingsMenu('#quality',name=>{
  quality=presets[name]
  renderer.setPixelRatio(Math.min(devicePixelRatio,quality.pixelRatio))
  if(weather) snow.set(weather,quality.flakes)
  dirty=true
})

settingsMenu('#snow',name=>{
  weather=name
  snow.set(weather,quality.flakes)
  dirty=true
})

canvas.addEventListener('webglcontextrestored',()=>{dirty=true})

controls.addEventListener('change',()=>{
  activeUntil=performance.now()+180
})

let current, atlas, selected, inspection, animateInspection
const loader=new GLTFLoader()
const library=await loader.loadAsync(import.meta.env.BASE_URL+'district.glb?v=7').then(prepareModels).catch(error=>{
  $('#wait').textContent='Не удалось загрузить модели. Обновите страницу.'
  throw error
})

const floor=new T.Mesh(new T.PlaneGeometry(160,160),new T.MeshStandardMaterial({color:0x8696a1}))
floor.rotation.x=-Math.PI/2
floor.position.y=-.015
floor.receiveShadow=true
const studio=new T.Group()
const exhaust=new T.Group()
const animateFurnace=furnacePreview(exhaust,library.Furnace)
studio.add(floor,exhaust)
const town=district(library,false)
const portrait=()=>innerWidth<innerHeight*.88
let isMap=false

function view(model) {
  dirty=true
  selected=model
  const tent=model?.name==='Tent'
  exhaust.visible=model?.name==='Furnace'
  fill.position.set(tent?-20:10,tent?14:7,tent?16:24)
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
  const panel=$('aside')
  panel.hidden=!selected
  controls.reset()
  const aspect=camera.aspect
  const target=controls.target

  if(model) {
    const [name,description,radius]=catalogue[model.name]
    inspection=library[model.name].clone()
    animateInspection=exhaust.visible?animateFurnace:mechanism(inspection)
    studio.add(inspection)
    scene.add(studio)
    const box=new T.Box3().setFromObject(inspection)
    const height=box.max.y
    const d=Math.max(height*2.18,radius*4.5,7)*Math.max(1,.79/aspect)
    box.getCenter(target)
    target.y-=portrait()?height*.28:0
    const angle=tent?new V(-.48,.32,.88):new V(.48,.4,.88)
    camera.position.copy(target).add(angle.normalize().multiplyScalar(d))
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
}

function navigate(map) {
  location.hash=map?'objects':'town'
  if(map===isMap) view()
}

window.onhashchange=()=>mode(location.hash==='#objects')
$('#town').onclick=()=>navigate(false)
$('#atlas').onclick=()=>navigate(true)
$('#reset').onclick=$('#close').onclick=()=>view()
$('#full').onclick=()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen()
document.onfullscreenchange=()=>$('#full').innerHTML=icon(document.fullscreenElement?'exit':'full')
let night=false
$('#sun').onclick=()=>{
  dirty=true
  night=!night
  $('#sun').innerHTML=icon(night?'moon':'sun')
  rim.intensity=night?560:1730
  fill.intensity=(night?.21:.52)*(selected?2.5:1)
  sky.intensity=night?.5:1.04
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
  if($('.choices:popover-open')) return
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
let hover
canvas.onpointermove=e=>{
  hover=!e.buttons&&!selected&&e.pointerType==='mouse'?e:null
  if(!hover) canvas.style.cursor=''
}
canvas.onpointerleave=()=>{hover=null}

window.onresize=()=>{
  dirty=true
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
let last=0,time=0

document.addEventListener('visibilitychange',()=>{
  last=0
  dirty=true
})

renderer.setAnimationLoop(ms=>{
  if(document.hidden) return
  const moving=ms<activeUntil
  const animated=!selected||!!animateInspection
  if(!dirty&&!moving&&!animated&&weather==='clear') return

  // Render at 30 Hz while watching the town, up to 60 Hz during camera motion.
  const interval=1000/(moving?60:30)
  if(!dirty&&ms-last<interval-1) return

  const dt=last?Math.min((ms-last)*.001,.1):0
  last=ms
  time+=dt
  dirty=false

  // Clear the near rim at long range. Low camera angles remain available in town.
  const onRim=!isMap&&!selected?T.MathUtils.smoothstep(controls.getDistance(),35,60):0
  controls.maxPolarAngle=T.MathUtils.lerp(1.48,1.01,onRim)
  controls.update()
  if(hover) {
    canvas.style.cursor=!selected&&pick(hover)?'pointer':''
    hover=null
  }
  $('#needle').style.transform='rotate('+(-controls.getAzimuthalAngle())+'rad)'
  const d=controls.getDistance()
  const storm=weather==='blizzard'
  const gust=storm ? .68+.21*Math.sin(time*1.17)+.11*Math.sin(time*2.43) : 0
  const haze=gust*(selected ? .24 : isMap ? .55 : 1)
  sun.intensity=(night?.61:2.14)*(1-haze*.38)
  scene.fog.near=d-(isMap||selected?0:13)-haze*15
  scene.fog.far=d+(selected?22:isMap?92:58)*(1-haze*.46)
  if(!selected) current.animate(time,camera,gust,dt)
  else if(animateInspection) animateInspection(time,gust,camera)
  if(fire.visible&&selected?.name!=='Mine') fire.intensity=32*library.Furnace.material.userData.burn.value.y
  updateShadows(selected?inspection:current.group,ms,quality)
  snow.update(dt,storm?6+gust*10:0)
  renderer.render(scene,camera)
})
