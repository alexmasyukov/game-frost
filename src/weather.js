import * as T from 'three'
import {random,texture} from './landscape.js'

const density=5

export function precipitation(scene,capacity) {
  // Preserve the settlement's random sequence when adding the storm particles.
  const positions=new Float32Array(capacity*density*3)
  for(let i=0;i<positions.length;i++) positions[i]=80*(i<capacity*3?random():Math.random())-40

  const geometry=new T.BufferGeometry()
  geometry.setAttribute('position',new T.BufferAttribute(positions,3))
  const material=new T.PointsMaterial({
    size:.154,map:texture('flake'),opacity:.87,transparent:true,depthWrite:false,color:0xe6f4ff
  })
  const snow=new T.Points(geometry,material)
  snow.renderOrder=3
  scene.add(snow)

  // Integrate the wind once per frame. Changing gust speed must not jump particles.
  const clock={value:0},travel={value:0},gust={value:0}
  material.onBeforeCompile=shader=>{
    Object.assign(shader.uniforms,{snowTime:clock,travel,gust})
    shader.vertexShader=`
      uniform float snowTime,travel,gust;
      varying vec2 direction;
      varying float stretch,visibility;
    `+shader.vertexShader.replace('#include <begin_vertex>',`
      vec3 transformed=position;
      float seed=float(gl_VertexID)*3.;
      float drift=.91*snowTime+.49*(cos(seed)-cos(seed+snowTime));
      float fall=1.45+.64*sin(seed);
      float speed=.85+.24*cos(seed*.31);
      float crosswind=.24+.12*sin(seed*.41);
      transformed.x=mod(position.x+drift+travel*speed+40.,80.)-40.;
      transformed.z=mod(position.z+travel*speed*crosswind+40.,80.)-40.;
      transformed.y=mod(position.y-fall*snowTime-travel*.085,40.);
    `).replace('#include <logdepthbuf_vertex>',`
      #include <logdepthbuf_vertex>
      direction=vec2(1.,0.);
      stretch=1.;
      visibility=1.;
      if(gust>0.) {
        float vx=speed*gust;
        vec2 flow=(mat3(modelViewMatrix)*vec3(vx,-fall-.085*gust,vx*crosswind)).xy;
        direction=flow/max(length(flow),.001);
        stretch=1.+length(flow)*(.29+.13*cos(seed*1.11));
        float width=max(1.25,gl_PointSize*(1.15+.57*sin(seed*1.7)));
        gl_PointSize=min(72.,width*stretch);
        visibility=(.48+.22*cos(seed*.83))*smoothstep(.8,5.,-mvPosition.z);
      }
    `)
    shader.fragmentShader=`
      varying vec2 direction;
      varying float stretch,visibility;
    `+shader.fragmentShader.replace('#include <map_particle_fragment>',`
      vec2 xy=vec2(gl_PointCoord.x-.5,.5-gl_PointCoord.y);
      vec2 p=vec2(dot(direction,xy),dot(vec2(-direction.y,direction.x),xy)*stretch);
      // Keep the narrow wind trails soft, even below one pixel on small screens.
      float alpha=stretch>1.?max(0.,1.-length(p)*2.):texture2D(map,gl_PointCoord).a;
      diffuseColor.a*=visibility*alpha;
    `)
  }

  return {
    set(mode,count) {
      snow.visible=mode!=='clear'
      geometry.setDrawRange(0,count*(mode==='blizzard'?density:1))
    },
    update(dt,wind) {
      if(!snow.visible) return
      clock.value+=dt
      gust.value=wind
      travel.value+=wind*dt
    }
  }
}
