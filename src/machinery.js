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
      const {PressLeft,PressRight,Flap}=model.morphTargetDictionary
      const {x,z}=model.position
      const yaw=model.rotation.y
      // Project the prevailing wind onto the tent's local cross-section.
      const across=Math.cos(yaw)-.24*Math.sin(yaw)
      const side=across>0?PressLeft:PressRight
      model.userData.moving=true
      const weights=model.morphTargetInfluences
      weights.fill(0)
      const exposure=.84+.16*Math.min(1,Math.abs(across))
      const delay=.12*x+.03*z

      return (time,gust=0)=>{
        const t=time-delay
        const storm=gust>0
        const cycle=MathUtils.euclideanModulo(t/(storm?1.32:2.16)+.055*Math.sin(t*1.83),1)
        // One pressure pulse across the whole canopy, then a shorter second hit.
        const hit=MathUtils.smoothstep(cycle,0,.13)*(1-MathUtils.smoothstep(cycle,.24,.46))
        const echo=MathUtils.smoothstep(cycle,.45,.55)*(1-MathUtils.smoothstep(cycle,.6,.91))
        const impact=hit+(.64+.16*Math.sin(t*2.4))*echo
        const snap=.61*Math.sin(18*t)+.39*Math.sin(27*t+delay)
        const strength=exposure*(storm ? .82+.18*gust : .43)
        weights[side]=strength*MathUtils.clamp(.14+.86*impact+.17*snap,0,1)
        // The loose door corners keep fluttering even as the roof springs back.
        const flick=.5+.31*Math.sin(22*t-1.2)+.19*Math.sin(33*t+delay)
        weights[Flap]=strength*flick*(.65+.35*impact)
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
