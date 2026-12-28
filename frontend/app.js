const root=document.querySelector('#workspace'),status=document.querySelector('[role=status]')
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
import {setupLanguage,t,errorText} from './locale.js'
import {label,localizeForm} from './localize-form.js'
const party=p=>label(p==='client'?'의뢰인':'후보사')
async function request(path,body,method='POST'){
  const response=await fetch('/api'+path,body?{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const data=await response.json()
  if(!response.ok)throw Error(data.error)
  return data
}
function card(c){
  const path='/candidates/'+c.id
  const intro=c.introduction
  return `<article><small>${esc(c.domain)}</small><h2>${esc(c.name)}</h2>
  <strong>${esc(label(c.verdict||'미평가'))}</strong> ${esc(c.reason||'')}
  <h3>조사 근거</h3>
  ${c.evidence.map(e=>`<p><a href="${esc(e.url)}" target="_blank" rel="noreferrer">${e.checked_at} ↗</a> ${esc(e.finding)}</p>`).join('')||t('미확인','No sources yet')}
  <details><summary>근거 추가</summary><form data-path="${path}/evidence">
  <input type="url" name="url" placeholder="출처 URL" required><input type="date" name="checked_at" aria-label="확인일" required><input name="finding" placeholder="확인 내용" required><button>근거 저장</button></form></details>
  <details><summary>평가 작성</summary><form data-path="${path}/assessment" data-method="PUT">
  <select name="verdict" aria-label="평가">${['보류','추천','제외'].map(v=>`<option value="${v}" ${v===c.verdict?'selected':''}>${v}</option>`).join('')}</select>
  <input name="reason" placeholder="판단 사유" value="${esc(c.reason||'')}" required><button>평가 저장</button></form></details>
  <h3>연락처 소개</h3><strong>${intro.allowed?t('소개 가능','Introduction approved'):t('차단 · ','Waiting for consent from ')+intro.missing.map(party).join(', ')+t(' 동의 필요','')}</strong>
  <details><summary>동의 이력 및 기록</summary>
  ${c.history.filter(h=>h.scope==='contact').map(h=>`<p>${h.recorded_at} UTC · ${party(h.party)} · ${label(h.status==='approved'?'동의':'철회')}</p>`).join('')}
  <form data-path="${path}/consents"><input type="hidden" name="scope" value="contact">
  <select name="party" required aria-label="당사자"><option value="">당사자 선택</option><option value="client">의뢰인</option><option value="candidate">후보사</option></select>
  <select name="status" required aria-label="동의 상태"><option value="">상태 선택</option><option value="approved">동의</option><option value="revoked">철회</option></select><button>기록 추가</button></form></details></article>`
}
import {attachSpeech} from './speech.js'
import {localizedServices} from './services.js'
let service,services,view,error
const panel=document.querySelector('#new')
document.addEventListener('invalid',event=>{
  const field=event.target
  field.setCustomValidity(field.validity.valueMissing
    ?t('필수 항목입니다.','This field is required.')
    :t('입력 형식을 확인하세요.','Check the format of this field.'))
},true)
for(const type of ['input','change']){
  document.addEventListener(type,e=>e.target.setCustomValidity?.(''))
}
const voice=document.querySelector('#speech-language')
let manualVoice=false
voice.onchange=()=>{manualVoice=true}
setupLanguage(()=>{
document.querySelectorAll('input,select').forEach(field=>field.setCustomValidity(''))
services=localizedServices()
service=services.find(s=>s.id===new URLSearchParams(location.search).get('service'))
document.title=t('KTB · 거래처 조사','KTB · Partner research')
document.querySelector('header a:last-of-type').textContent=t('서비스 선택','Services')
document.querySelector('#voice-label').textContent=t('음성 입력 언어','Dictation language')
if(!manualVoice)voice.value=t('ko-KR','en-US')
if(service){
  document.querySelector('#title').textContent=service.title
  document.querySelector('#back').href='/#'+service.id
  document.querySelector('#back').textContent='← '+service.goal
  document.querySelector('#guide').textContent=service.example
  panel.querySelectorAll('input').forEach((input,i)=>input.placeholder=service.fields[i])
  panel.querySelectorAll('.dictation small').forEach(el=>el.textContent='')
}else{
  document.querySelector('#title').textContent=t('의뢰 관리','My requests')
  document.querySelector('#back').textContent=t('← 처음으로','← Home')
  panel.innerHTML='<summary>새 의뢰 등록</summary><a href="/">서비스 선택하기 →</a>'
}
attachSpeech(panel)
localizeForm(panel)
if(view)draw(...view,true)
status.textContent=error?errorText(error):root.inert?t('불러오는 중…','Loading…'):view||service?'':t('등록된 의뢰가 없습니다.','No requests yet.')
})
async function render(id){
  error=null
  status.textContent=t('불러오는 중…','Loading…')
  root.inert=true
  try{
    const list=(await request('/requests')).filter(r=>!service || r.service===service.id)
    const current=list.find(r=>r.id===Number(id))||list[0]
    if(!current){status.textContent=service?'':t('등록된 의뢰가 없습니다.','No requests yet.');return}
    const path='/requests/'+current.id
    const rows=await request(path+'/comparison')
    if(id)history.replaceState(null,'','#'+current.id)
    panel.open=!!service && !id
    view=[list,current,rows,path]
    draw(...view)
    status.textContent=''
  }catch(e){error=e.message;status.textContent=errorText(error)}
  finally{root.inert=false}
}
function draw(list,current,rows,path,preserve=false){
    const values=Array.from(root.querySelectorAll('input,select'),el=>el.value)
    const opened=Array.from(root.querySelectorAll('details'),el=>el.open)
    root.innerHTML=`<label>${t('의뢰 선택','Select a request')}　<select id="pick">${list.map(r=>`<option value="${r.id}" ${current.id===r.id?'selected':''}>#${r.id} · ${esc(r.product)} / ${esc(r.country)}</option>`).join('')}</select></label>
    <p>${services.find(s=>s.id===current.service)?.title||t('기존 의뢰','Legacy request')} · ${t('선정 기준','Criteria')}　${esc(current.criteria)}</p>
    <form data-path="${path}/candidates"><input name="name" placeholder="후보 회사명" required><input name="domain" placeholder="회사 도메인" required><button>후보 추가</button></form>
    <h2>${t('후보 비교','Compare candidates')} · ${rows.length}</h2><div>${rows.map(card).join('')||t('비교할 후보를 추가하세요.','Add a candidate to start comparing.')}</div>`
    localizeForm(root)
    attachSpeech(root)
    if(preserve){
      root.querySelectorAll('input,select').forEach((el,i)=>el.value=values[i])
      root.querySelectorAll('details').forEach((el,i)=>el.open=opened[i])
    }
    root.querySelector('#pick').onchange=e=>render(e.target.value)
}
document.onsubmit=async e=>{
  e.preventDefault()
  const f=e.target
  const submit=f.querySelector('button:not([type="button"])')
  submit.disabled=true
  try{
    const body=Object.fromEntries(new FormData(f))
    if(f.dataset.path==='/requests')body.service=service.id
    const result=await request(f.dataset.path,body,f.dataset.method)
    f.reset()
    await render(f.dataset.path==='/requests'?result.id:location.hash.slice(1))
  }catch(err){error=err.message;status.textContent=errorText(error);status.scrollIntoView()}
  finally{submit.disabled=false}
}
render(location.hash.slice(1))

