import {rig} from './walkers.js'

export function mechanism(model,phase=0) {
  switch(model.name){
    case 'Walker':
      return rig(model)
    case 'Extractor': {
      const wheel=model.getObjectByName('Flywheel')
      const ram=model.getObjectByName('Ram')

      return time=>{
        const rotation=time*2.35+phase
        wheel.rotation.z=rotation
        ram.position.y=.99+.53*Math.sin(rotation)
      }
    }
    case 'Mine': {
      const cart=model.getObjectByName('CoalCart')

      return time=>{
        cart.position.z=.97+2.5*Math.sin(time*.62)
      }
    }
  }
}
