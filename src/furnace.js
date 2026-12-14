import * as T from 'three'

// The flue lining and both fireboxes share the same burn, with local tongues of heat.
export function furnaceMaterial(base) {
  const material=base.clone()
  const burn=material.userData.burn={value:new T.Vector2(0,1)}
  material.onBeforeCompile=shader=>{
    base.onBeforeCompile(shader)
    shader.uniforms.burn=burn
    shader.fragmentShader='uniform vec2 burn;\n'+shader.fragmentShader.replace(
      '#include <emissivemap_fragment>',`#include <emissivemap_fragment>
      if(surface.x>0.) {
        float t=burn.x;
        float h=localPos.y;
        float a=atan(localPos.z,localPos.x);
        float flicker=sin(5.*a+2.4*h-6.3*t+.8*sin(9.*a-3.*t))
                    +.55*sin(11.*a+4.*h-10.4*t);
        float power=burn.y*(1.+.26*flicker);
        if(h>9.5) {
          // The glow dies away towards the soot-blackened lip.
          float heat=1.-smoothstep(11.65,12.86,h-.19*flicker-.18*(burn.y-1.));
          diffuseColor.rgb*=.08+.38*heat;
          totalEmissiveRadiance=vec3(2.4,.26,.018)*heat*heat*power;
        } else {
          totalEmissiveRadiance*=power*vec3(1.,.75+.45*power,1.);
        }
      }`)
  }
  return material
}

// Add to the existing smoke and glow batches. Particle positions are in world space.
export function furnaceEffects(model,smoke,lights) {
  const burn=model.material.userData.burn.value
  const origin=model.localToWorld(new T.Vector3(0,11.92,0))
  const scale=model.scale.x
  const hot=new T.Color(0xc36749),soot=new T.Color(0x445868)
  const glows=[]
  const puffs=Array.from({length:40},(_,i)=>({
    position:new T.Vector3(),color:new T.Color(),phase:i/40,angle:0
  }))
  smoke.push(...puffs)

  function glow(x,y,z,size,strength) {
    const light={
      position:model.localToWorld(new T.Vector3(x,y,z)),color:new T.Color(0xff5423),
      width:size*scale,height:size*scale,strength,angle:0
    }
    lights.push(light)
    glows.push(light)
  }

  for(let j=0;j<8;j++){
    const a=j*Math.PI/4
    glow(2*Math.sin(a),6,2*Math.cos(a),6,.26)
    glow(3*Math.sin(a),1.42,3*Math.cos(a),5,.19)
  }
  glow(0,12.45,0,3.1,.83)
  glow(0,12.94,0,5.4,.38)

  return (time,gust)=>{
    const power=1+.32*Math.sin(2.21*time)+.23*Math.sin(5.47*time+.3)
      +.12*Math.sin(11.8*time)+.08*Math.sin(19.7*time+1.6)
    burn.set(time,power)
    for(const light of glows) light.opacity=light.strength*power

    for(const p of puffs) {
      const t=(p.phase+time*.116)%1
      // Rise vertically inside the liner. Only the exposed smoke catches the wind.
      const rise=17*t-5*t*t
      const free=Math.max(0,rise-.91)
      const spread=T.MathUtils.smoothstep(free,0,2.4)
      const drift=free*spread
      const sway=Math.sin(p.phase*37+4*t)
      p.position.copy(origin)
      p.position.y+=scale*(rise-.61*gust*drift)
      p.position.x+=scale*drift*(t+.12+gust*1.29+.14*sway)
      p.position.z+=scale*drift*(.11*Math.cos(t*8+p.phase*17)+gust*.31)
      p.width=p.height=scale*(1.26+.25*sway+free*1.04)
      p.opacity=(.34+.23*spread)*(1-t)**1.4*T.MathUtils.smoothstep(t,0,.045)
      p.angle=p.phase*21+t
      p.color.copy(hot).multiplyScalar(power).lerp(soot,T.MathUtils.smoothstep(free,0,1.7))
    }
  }
}
