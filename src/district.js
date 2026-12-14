import { billboards } from './billboards.js'
import { patrol, batchLimbs } from './walkers.js'
import { mechanism } from './machinery.js'
import { furnaceEffects } from './furnace.js'
import * as T from 'three'
import { random, texture, ground, forest, basin, mineSite } from './landscape.js'

export const catalogue = {
  Furnace:['Теплоцентр','Три яруса котлов питают паром кольцевую сеть поселения.',3.9],
  Lodge:['Жилой барак','Медный теплообменник на сводчатой крыше подогревает воздух для жилого отсека.',3.5],
  Hospital:['Лазарет','Из трёх баллонов на крыше пар поступает в стерилизаторы перевязочной.',3.7],
  Foundry:['Литейный цех','Пара шестерён на фасаде передаёт вращение от паровой машины к воздуходувке печи.',4.2],
  Tent:['Палатка','Брезентовое укрытие с чугунной печью для первой зимовки.',2.61],
  Garden:['Оранжерея','Пар из городской сети согревает грядки под стеклянным куполом.',3.44],
  Aerostat:['Аэростат','С привязного аэростата разведчики ищут проходы в ледяных скалах.',2.69],
  Cistern:['Водонапорная башня','Талая вода поступает в бак на фермах и самотёком идёт к котлам.',2.53],
  Derrick:['Паровой кран','Тросовая лебёдка поднимает уголь и ящики с припасами.',2.6],
  Freight:['Припасы','Ящики на стальных уголках и бочки в железных обручах.',1.74],
  Lamp:['Газовый фонарь','Два рожка освещают дорогу вдоль паровой магистрали.',.63],
  Heater:['Обогреватель','Промежуточный узел отопления с ручным вентилем подачи пара.',1.09],
  Deadwood:['Сухое дерево','От кроны на краю впадины остались только обледеневшие ветви.',2.1],
  Windthrow:['Бурелом','Порывы ветра пригнули мёртвый ствол к земле.',2.3],
  Snag:['Сухостой','Уцелевшие сучья покрыты инеем.',1.43],
  Walker:['Паровой ходок','Шесть опор поочерёдно несут котёл. Четыре гибких захвата подбирают грузы со снега.',3.38],
  Canteen:['Столовая','Над общей кухней поднимается вытяжной фонарь. Пар из городской магистрали греет два котла у входа.',3.98],
  Hothouse:['Теплица','По боковым трубам идёт горячая вода. Два вентилятора на крыше гонят тёплый воздух вдоль грядок.',4.16],
  Extractor:['Угледобытчик','Маховик приводит в движение тяжёлый поршень. По обе стороны станины скапливается уголь.',3.22],
  Mine:['Угольная шахта','Вентилятор у входа вытягивает угольную пыль из штольни. По рельсам выходит гружёная вагонетка.',4.8]
}

const tau=Math.PI*2
const glow=texture('glow'),smog=texture('smoke')
const V=T.Vector3
const polar=(r,a,y)=>new V(Math.sin(a)*r,y,Math.cos(a)*r)

export function furnacePreview(group,model) {
  const smoke=[],lights=[]
  const animate=furnaceEffects(model,smoke,lights)
  const drawMist=billboards(group,smoke,smog)
  const drawLights=billboards(group,lights,glow,true)

  return (time,gust,camera)=>{
    animate(time,gust)
    drawMist(camera)
    drawLights(camera)
  }
}

export function district(library,isMap,portrait) {
  const group=new T.Group()
  const motions=[]
  let walkerCount=0
  const models=[],footprints=[],plumes=[],lightSources=[],wires=[]
  const exhaust=[],firelight=[]
  const point=(model,x,y,z)=>model.localToWorld(new V(x,y,z))
  const wire=(a,b)=>wires.push(a,b)

  const ember=new T.Color(0xff5423)

  function lamp(position,size,strength) {
    lightSources.push({
      position,width:size,height:size,color:ember,angle:0,
      strength:strength*(size>5?.65:.32),phase:lightSources.length
    })
  }

  function add(key,x,z,yaw=0,scale=1) {
    const model=library[key].clone()
    model.position.set(x,0,z)
    model.rotation.y=yaw
    model.scale.setScalar(scale)
    group.add(model)
    models.push(model)
    const motion=key==='Walker'&&!isMap?patrol(model,walkerCount++):mechanism(model,x)
    if(motion) motions.push(motion)
    if(key==='Walker') motions.push(batchLimbs(model))
    if(key!=='Walker'||isMap) footprints.push([x,z,catalogue[key][2]*scale])

    function emit(u,h,v,width,drift) {
      plumes.push([point(model,u,h,v),width,drift])
    }

    if(key==='Mine') {
      for(const s of [-1,1]) lamp(point(model,s*2.52,2.76,2.15),3.72,.91)
    } else if(key==='Extractor') {
      for(const s of [-1,1]) emit(s*2.04,5.4,-.04,1.13,3.1)
    } else if(key==='Canteen') {
      emit(0,6.83,0,1.43,4.4)
      for(const s of [-1,1]) emit(s*1.99,1.73,2.97,.46,1.16)
      for(const s of [-1,1]) lamp(point(model,s*1.12,2.08,3.77),3.28,.61)
    } else if(key==='Hothouse') {
      emit(0,5.16,-1.68,.76,1.74)
      lamp(point(model,0,3.31,3.93),3.34,.43)
    } else if(key==='Furnace') {
      motions.push(furnaceEffects(model,exhaust,firelight))
      for(const s of [-1,1]) emit(s*1.11,11.99,1.11,.66,2.64)
      emit(1.66,10.87,0,1,3)
      emit(-1.66,10.87,0,1,3)
    } else if(key==='Lamp') {
      for(const s of [-1,1])lamp(point(model,s*.77,3.6,0),3.86,.83)
      lamp(point(model,0,.13,0),4,.33)
    } else if(key==='Heater') {
      lamp(point(model,0,1.65,.7),3.52,.69)
      emit(0,4,0,.82,2)
    } else if(key==='Garden') {
      lamp(point(model,0,2,2.93),6,.39)
    } else if(key==='Aerostat') {
      lamp(point(model,0,5.72,0),3,.65)
    } else if(key==='Foundry') {
      emit(1.23,10.82,-2.2,2.11,6)
      emit(-1.23,9.08,-2.2,1.46,5)
      lamp(point(model,0,1.63,3.99),5,.51)
    } else if(key==='Tent') {
      emit(.99,3.98,-1.23,.74,2.35)
      lamp(point(model,0,1.26,2.42),3.73,.67)
    } else if(key==='Lodge'||key==='Hospital') {
      const h=key==='Lodge'?5.2:7.12
      emit(key==='Lodge'?1.2:1.39,h,key==='Lodge'?-1.36:-1.3,.98,3.16)
      lamp(point(model,0,1.84,3.61),4.69,.68)
      for(const s of [-1,1]) lamp(point(model,s*(key==='Lodge'?2.64:2.95),1.7,.69),3.97,.32)
    }

    return model
  }

  if(isMap) {
    const order=[
      'Furnace','Aerostat','Foundry','Cistern','Mine',
      'Hospital','Lodge','Canteen','Hothouse','Garden',
      'Tent','Derrick','Extractor','Heater','Lamp',
      'Deadwood','Windthrow','Snag','Freight','Walker'
    ]
    const scales={Furnace:.79,Aerostat:.76,Foundry:.87,Derrick:.9,Freight:1.38,Lamp:1.3,Heater:1.42,Walker:1.24}
    const cols=portrait?4:5,rows=order.length/cols

    order.forEach((key,i)=>{
      const x=(i%cols-(cols-1)/2)*(portrait?10.6:14)
      const z=(Math.floor(i/cols)-(rows-1)/2)*13
      add(key,x,z,-.42,scales[key]??1)
    })
  } else {
    add('Furnace',0,0,-.23)
    const ring=(keys,r,offset,scale)=>{
      keys.forEach((key,i)=>{
        const a=(i+offset)*tau/keys.length
        const p=polar(r,a,0)
        if(key) add(key,p.x,p.z,a+Math.PI+(random()-.5)*.16,scale)
      })
    }
    ring(['Tent','Lodge','Garden','Hospital','Lodge','Heater','Lodge','Tent'],10.55,.5,.89)
    ring(['Tent','Canteen','Lodge','Cistern','Lodge','Foundry','Freight','Derrick',
          'Foundry','Lodge','Aerostat','Lodge','Hospital','Tent','Hothouse','Tent'],19.72,.5,.91)
    ring(['Freight','Tent','Tent','Heater',null,null,'Tent','Freight',
          'Tent','Tent','Freight','Heater','Tent','Freight','Tent','Tent'],26,.54,.73)

    for(let j=0;j<8;j++) {
      const a=j*tau/8
      const p=polar(6.42,a+.155,0)
      const q=polar(15.39,a+.078,0)
      add('Lamp',p.x,p.z,a,.86)
      add('Lamp',q.x,q.z,a)
      const f=polar(15.08,a-.153,0)
      add(j%3===1?'Heater':'Freight',f.x,f.z,a+.16,.74)

      for(const [r1,h1,r2,h2,bend] of [[2,8.52,6.42,3.6,.61],[6.42,3.6,15.39,4.1,1.46]]) {
        const start=polar(r1,a+.155,h1), end=polar(r2,a+(r2>10?.078:.155),h2)
        let prev=start
        for(let k=1;k<=20;k++) {
          const t=k/20
          const next=start.clone().lerp(end,t)
          next.y-=4*bend*t*(1-t)
          wire(prev,next)
          prev=next
        }
      }
    }

    const yaw=mineSite.bearing-Math.PI
    const shaft=polar(mineSite.radius,mineSite.bearing,0)
    const mine=add('Mine',shaft.x,shaft.z,yaw)
    const pitLight=new T.PointLight(0xff743d,11,6,1.5)
    pitLight.position.set(0,3.4,1.86)
    mine.add(pitLight)
    for(const s of [-1,1]){
      const pad=new V(s*5.42,0,3.56).applyAxisAngle(new V(0,1,0),yaw).add(shaft)
      add('Extractor',pad.x,pad.z,yaw-s*.12,.92)
    }

    for(let i=0;i<5;i++) add('Walker',0,0)
    group.add(forest(library),basin())
    infrastructure(group)
    const cable=new T.BufferGeometry().setFromPoints(wires)
    group.add(new T.LineSegments(cable,new T.LineBasicMaterial({color:0x201e20})))
  }

  const terrain=ground(isMap,footprints)
  group.add(terrain)

  function dispose(){
    terrain.geometry.dispose()
    terrain.material.dispose()
    group.traverse(obj=>{
      if(obj.isInstancedMesh) obj.dispose()
      if(obj.geometry?.isInstancedBufferGeometry) {
        obj.geometry.dispose()
        obj.material.dispose()
      }
    })
  }

  const steam=[]
  const haze=[]
  const mistColor=new T.Color(0xb6dcf5)
  const soot=new T.Color(0x445868)
  const vapour=new T.Color(0xc7d4d9)

  if(!isMap){
    for(let j=0;j<46;j++){
      const position=polar(16+random()*22,j*2.4,random()*8)
      haze.push({
        position,x:position.x,z:position.z,altitude:position.y,phase:j,width:14+random()*18,height:3.4+random()*5,
        color:mistColor,opacity:.19,angle:0
      })
    }
  }

  for(const [origin,width,drift] of plumes) {
    const count=width>2?22:9
    for(let j=0;j<count;j++) {
      steam.push({
        position:new V(),origin,w:width,h:drift,off:(j+random())/count,sway:random()-.5,
        color:width>1.25?soot:vapour
      })
    }
  }

  const drawMist=billboards(group,[...haze,...steam,...exhaust],smog)
  const drawLights=billboards(group,[...lightSources,...firelight],glow,true)

  let drift=0
  const flow=new V()

  function animate(time,camera,gust=0,dt=0) {
    for(const motion of motions) motion(time,gust)
    if(gust) {
      drift+=dt*(4+gust*6)
      camera.updateMatrixWorld()
      flow.set(1,0,.24).transformDirection(camera.matrixWorldInverse)
    }
    for(const mist of haze) {
      if(!gust) {
        mist.position.x=mist.x+Math.sin(mist.phase+time*.18)*4
        mist.position.y=mist.altitude
        mist.position.z=mist.z
        mist.opacity=.19
        mist.angle=0
        continue
      }
      const x=T.MathUtils.euclideanModulo(mist.x+drift*(.84+.24*Math.cos(mist.phase))+40,80)-40
      mist.position.x=x
      mist.position.z=mist.z+x*.24
      mist.position.y=.42+mist.altitude*.27+.33*Math.sin(time*2+mist.phase)
      mist.opacity=(.23+.42*gust)*(1-T.MathUtils.smoothstep(Math.abs(x),28,40))
      mist.angle=Math.atan2(flow.y,flow.x)+.07*Math.sin(mist.phase+time)
    }
    for(const p of steam) {
      const {origin,w,h,off,sway}=p
      const t=(off+time*(.45/(w+.74)))%1
      p.position.copy(origin)
      p.position.y+=h*(t*.8+Math.sin(t*1.68)*.39)*(1-.61*gust)
      p.position.x+=h*t*(t+.12+gust*1.29)+sway*t*w*.7
      p.position.z+=Math.cos(8*t+off*6)*w*.24*t+h*t*gust*.31
      p.opacity=(1-t)**1.4*(w>1.25?.63:.33)
      p.angle=off*21+t
      p.width=p.height=w*(.63+t*2.54)
    }

    for(const light of lightSources) {
      light.opacity=light.strength*(1+.045*Math.sin(time*4+light.phase))
    }
    drawLights(camera)
    drawMist(camera)
  }

  return {group,models,animate,dispose}
}

function infrastructure(group) {
  const placed=[],pipes=[]
  const item=new T.Object3D()
  const put=(p,yaw,x,y,z,col,parts=placed)=>{
    item.position.copy(p)
    item.rotation.y=yaw
    item.scale.set(x,y,z)
    item.updateMatrix()
    parts.push([item.matrix.clone(),new T.Color(col)])
  }

  for(const r of [5.24,14.27,23.73]) {
    const n=Math.floor(tau*r/.46)
    for(let i=0;i<n;i++) {
      const a=i*tau/n
      put(polar(r+.62,a,.01+random()*.054),a,.27,.09,1.48,random()<.62?0x615549:0x83776d)
      for(const dr of [0,1.23]) put(polar(r+dr,a,.11),a,.54,.092,.071,0x433d36)
    }
  }

  for(let j=0;j<8;j++) {
    const a=j*tau/8
    const main=r=>{
      const p=polar(r,a,.19)
      p.x-=1.23*Math.cos(a)
      p.z+=1.23*Math.sin(a)
      return p
    }

    put(main(15.25),a,.241,.241,24.3,0x844629,pipes)
    for(let i=0;i<18;i++) {
      const r=3.23+i*1.35
      put(main(r),a,.332,.332,.162,0x393839,pipes)
      put(main(r+.092),a,.3,.3,.039,0xa77944,pipes)
    }
    for(let i=0;i<90;i++) {
      const track=polar(3.23+i*.27,a,.018)
      put(track,a,1.33,.06,.18,0x54483d)
    }
  }

  function batch(shape,entries,metalness) {
    const surface=new T.MeshStandardMaterial({flatShading:true,metalness,roughness:.68})
    const mesh=new T.InstancedMesh(shape,surface,entries.length)
    entries.forEach(([matrix,color],i)=>{
      mesh.setMatrixAt(i,matrix)
      mesh.setColorAt(i,color)
    })
    mesh.receiveShadow=true
    group.add(mesh)
  }

  batch(new T.BoxGeometry(),placed,.14)
  batch(new T.CylinderGeometry(.5,.5,1,10).rotateX(Math.PI/2),pipes,.49)
}
