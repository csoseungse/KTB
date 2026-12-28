import {localizedServices} from './services.js'
import {setupLanguage,t} from './locale.js'

const home=document.querySelector('#home')
const detail=document.querySelector('#detail')
const nav=document.querySelector('#services')
const description=document.querySelector('.hero p')
const original=description.textContent
let services
setupLanguage(()=>{
  services=localizedServices()
  document.title=t('KTB · 코리아 트레이드 브릿지','KTB · Korea Trade Bridge')
  document.querySelector('header a:last-of-type').textContent=t('의뢰 관리 ↗','My requests ↗')
  document.querySelector('.hero small').textContent=t('코리아 트레이드 브릿지','Korea Trade Bridge')
  document.querySelector('.hero h1').innerHTML=t('한국과 세계를 잇는<br>무역 파트너 찾기','Find trade partners<br>in Korea and abroad')
  description.textContent=t(original,'KTB researches companies that meet your requirements and compares them with sources you can check. We introduce you when both parties agree.')
  document.querySelector('#home h2').textContent=t('어떤 서비스를 찾으세요?','Which service do you need?')
  nav.setAttribute('aria-label',t('서비스 선택','Choose a service'))
  nav.innerHTML=services.map(s=>`
  <a href="#${s.id}" title="${s.goal}" aria-label="${s.title} · ${s.goal}">${s.title}</a>
`).join('')
  show()
})

function show(){
  const id=location.hash.slice(1)
  if(/^\d+$/.test(id))return location.replace('/research.html#'+id)
  const s=services.find(item=>item.id===id)
  home.hidden=!!s
  detail.hidden=!s
  if(s){
    detail.innerHTML=`<a href="#home">← ${t('전체 서비스','All services')}</a>
      <h1 tabindex="-1">${s.title}</h1>
      <article><small>${s.goal}</small><h2>${s.intro}</h2>
      <h3>${t('의뢰 전에 준비해 주세요','What to prepare')}</h3><ul>${s.fields.map(f=>'<li>'+f+'</li>').join('')}</ul>
      <p>${s.example}</p>
      <a class="next" href="/research.html?service=${s.id}">${t('의뢰 작성하기','Start a request')} →</a></article>`
    detail.querySelector('h1').focus()
  }
  window.scrollTo(0,0)
}
window.addEventListener('hashchange',show)
