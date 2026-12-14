import {rig} from './walkers.js'

export function mechanism(model,phase=0) {
  function moving(name) {
    const part=model.getObjectByName(name)
    part.userData.moving=true
    return part
  }

  switch(model.name){
    case 'Tent': {
      const {WindSin,WindCos}=model.morphTargetDictionary
      const weights=model.morphTargetInfluences
      // Delay the wave across the camp in the same direction as the snow.
      const delay=.46*model.position.x+.11*model.position.z

      return (time,gust=0)=>{
        const wave=3.4*time-delay+.35*Math.sin(1.7*time+delay)
        const strength=.35+.09*Math.sin(1.16*time-delay)+.55*gust
        weights[WindSin]=strength*Math.cos(wave)
        weights[WindCos]=-strength*Math.sin(wave)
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
