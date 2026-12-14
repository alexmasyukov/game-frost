export const $ = selector => document.querySelector(selector)

const paths = {
  town: 'M2 20h20M4 20V11l4-3 3 3v9m-3-6v2m3-6V5h4v7m-5-7h6m-3-3v1m2 17v-7l3-2 3 2v7m-3-5v2',
  atlas:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
  sun:'M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0',
  moon:'M20 14A9 9 0 0 1 10 3a9 9 0 1 0 10 11Z',
  snow:'M12 2v20M9 4l3 3 3-3M9 20l3-3 3 3M3 7l18 10M3 17 21 7M7 6l.6 3.6-3.6 1M17 6l-.6 3.6 3.6 1M7 18l.6-3.6-3.6-1M17 18l-.6-3.6 3.6-1',
  blizzard:'M2 7h12a2.5 2.5 0 1 0-2.5-2.5M4 11h15a2.5 2.5 0 1 1-2.5 2.5M3 15h7a2.5 2.5 0 1 1-2.5 2.5M18 17v5m-2.2-3.7 4.4 2.4m0-2.4-4.4 2.4',
  quality:'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h5m4 0h9M11 6a2 2 0 1 1-4 0 2 2 0 1 1 4 0M17 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0M12 18a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  full:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6',
  exit:'M9 3v6H3m18 0h-6V3m0 18v-6h6M3 15h6v6',
  minus:'M5 12h14', plus:'M5 12h14M12 5v14',
  reset:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M12 1v5m0 12v5M1 12h5m12 0h5M14 12a2 2 0 1 1-4 0 2 2 0 1 1 4 0',
  close:'M6 6l12 12M6 18 18 6', prev:'M15 5l-7 7 7 7', next:'M9 5l7 7-7 7'
}

export function icon(name) {
  const mouse = '<rect x="5" y="2" width="14" height="20" rx="7"/>'
  const fill = name==='pan' ? 'M13 4q5 0 4.8 6H13Z' : 'M11 4q-5 0-4.8 6H11Z'
  const buttons = name==='wheel' ? '<path d="M12 6v5" stroke-width="2.6"/>' : '<path d="'+fill+'" fill="currentColor"/>'
  const body = paths[name] ? '<path d="'+paths[name]+'"/>' : mouse+buttons
  return '<svg viewBox="0 0 24 24" aria-hidden="true">'+body+'</svg>'
}

document.querySelectorAll('[data-icon]').forEach(el => {
  el.insertAdjacentHTML('afterbegin',icon(el.dataset.icon))
  if(el.title) el.setAttribute('aria-label',el.title)
})

function radial(n,d) {
  return Array.from({length:n},(_,i)=>'<path transform="rotate('+360*i/n+')" d="'+d+'"/>').join('')
}

$('#crest').innerHTML = '<circle r="23"/><circle r="20"/><circle r="6"/>'+
  radial(12,'M-2-23v-3h4v3')+radial(6,'M0-31V-6m-5-10 5 5 5-5M-2-19l2 2 2-2')
$('#compass').innerHTML = '<circle r="24"/><circle r="21"/>'+radial(32,'M0-21v3')+
  '<g id="needle"><path d="M0-17 4 1 0-2-4 1Z" fill="currentColor"/><path d="M0 17 4 1 0-2-4 1Z"/></g>'

export function settingsMenu(id,apply) {
  const button=$(id)
  const panel=button.popoverTargetElement
  const options=[...panel.querySelectorAll('[data-preset]')]
  const key='north-reach.'+button.id
  const label=button.title
  const weather=button.id==='snow'
  let chosen=weather?new URLSearchParams(location.search).get('weather'):null
  try { chosen??=localStorage.getItem(key) } catch { /* Storage can be disabled. */ }

  function select(option) {
    const name=option.dataset.preset
    for(const item of options) item.setAttribute('aria-pressed',item===option)
    button.title=label+' — '+option.textContent.toLowerCase()
    button.setAttribute('aria-label',button.title)
    if(weather) button.innerHTML=icon(name==='blizzard'?'blizzard':'snow')
    apply(name)
  }

  const initial=options.find(item=>item.dataset.preset===chosen)
  select(initial??panel.querySelector('[data-default]')??options[0])

  for(const option of options) {
    option.onclick=()=>{
      select(option)
      panel.hidePopover()
      button.focus({preventScroll:true})
      const name=option.dataset.preset
      if(weather) {
        const current=new URL(location.href)
        current.searchParams.set('weather',name)
        history.replaceState(history.state,'',current)
      }
      try { localStorage.setItem(key,name) } catch { /* Session only. */ }
    }
  }
}
