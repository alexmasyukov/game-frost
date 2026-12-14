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
      const {PressLeft,PressRight,Flap,WaveCos,WaveSin}=model.morphTargetDictionary
      const {x,z}=model.position
      const yaw=model.rotation.y
      // Project the prevailing wind onto the tent's local cross-section.
      const across=Math.cos(yaw)-.24*Math.sin(yaw)
      const along=Math.sin(yaw)+.24*Math.cos(yaw)
      const side=across>0?PressLeft:PressRight
      const travel=along>0?-2*Math.PI:2*Math.PI
      model.userData.moving=true
      const weights=model.morphTargetInfluences
      weights.fill(0)
      const exposure=.84+.16*Math.min(1,Math.abs(across))
      const delay=.12*x+.03*z

      return (time,gust=0)=>{
        const t=time-delay
        const storm=gust>0
        // Leave the fabric at rest between isolated gusts.
        const cycle=MathUtils.euclideanModulo(t+.24*Math.sin(.87*t),storm ? 4.2 : 6.6)
        const u=cycle/(storm ? 1.7 : 2.1)
        if(u>=1) {
          weights.fill(0)
          return
        }

        const strength=exposure*(storm ? .82+.18*gust : .46)
        const load=MathUtils.smoothstep(u,0,.22)*(1-MathUtils.smoothstep(u,.39,.94))
        weights[side]=strength*load
        // Slide a single diagonal crest through the canvas as the pressure eases.
        const progress=MathUtils.smoothstep(u,.09,1)
        const wave=(across>0?1:-1)*strength*Math.sin(Math.PI*progress)
        weights[WaveCos]=wave*Math.cos(travel*progress)
        weights[WaveSin]=wave*Math.sin(travel*progress)
        weights[Flap]=strength*Math.sin(Math.PI*u)*(.5+.31*Math.sin(17*u)+.19*Math.sin(26*u))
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
