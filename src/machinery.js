import {MathUtils} from 'three'
import {rig} from './walkers.js'

export function mechanism(model,phase=0) {
  function moving(name) {
    const part=model.getObjectByName(name)
    part.userData.moving=true
    return part
  }

  switch(model.name){
    case 'Tent': {
      const {PressLeft,PressRight}=model.morphTargetDictionary
      const {x,z}=model.position
      const yaw=model.rotation.y
      // Project the prevailing wind onto the tent's local cross-section.
      const across=Math.cos(yaw)-.24*Math.sin(yaw)
      const side=across>0?PressLeft:PressRight
      model.morphTargetInfluences.fill(0)
      const exposure=.74+.26*Math.min(1,Math.abs(across))
      const delay=.12*x+.03*z

      return (time,gust=0)=>{
        const t=time-delay
        const cycle=MathUtils.euclideanModulo(t/2.65+.046*Math.sin(t*1.27),1)
        const press=MathUtils.smoothstep(cycle,0,.29)
        const release=1-MathUtils.smoothstep(cycle,.39,.91)
        const load=.58+.06*Math.sin(t*.92)+.36*gust
        model.morphTargetInfluences[side]=exposure*load*press*release
      }
    }
    case 'Walker': {
      const animate=rig(model)
      return time=>animate(time)
    }
    case 'Foundry': {
      const gear=moving('BullGear')
      const pinion=moving('Pinion')
      const axis=Math.atan2(pinion.position.y-gear.position.y,pinion.position.x-gear.position.x)

      // A 20:12 gear train with half a tooth of offset at the contact point.
      return time=>{
        const turn=time*.49+phase
        gear.rotation.z=axis+turn
        pinion.rotation.z=axis+Math.PI/12-turn*20/12
      }
    }
    case 'Hothouse': {
      const intake=moving('Intake')
      const outlet=moving('Outlet')

      return time=>{
        intake.rotation.y=phase+time*2.1
        outlet.rotation.y=phase-time*1.63
      }
    }
    case 'Extractor': {
      const wheel=moving('Flywheel')
      const ram=moving('Ram')

      return time=>{
        const rotation=time*2.35+phase
        wheel.rotation.z=rotation
        ram.position.y=.99+.53*Math.sin(rotation)
      }
    }
    case 'Mine': {
      const cart=moving('CoalCart')
      const fan=moving('DraftFan')

      return time=>{
        fan.rotation.z=time*2.36
        cart.position.z=.97+2.5*Math.sin(time*.62)
      }
    }
  }
}
