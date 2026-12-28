const root=document.querySelector('#workspace'),status=document.querySelector('[role=status]')
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
import {setupLanguage,t,errorText,lang} from './locale.js'
import {label,localizeForm} from './localize-form.js'
import {authenticated,session} from './session.js'
const account=await session()
const mail=(await request('/mail-available')).enabled
const admin=account.role==='admin'
const ops=document.querySelector('#ops')
async function monitor(){
  if(!admin)return
  ops.hidden=false
  ops.querySelector('summary').textContent=t('운영 상태','Operations')
  const output=ops.querySelector('p')
  try{
    const data=await request('/operations')
    const state=v=>v?t('설정됨','Configured'):t('미설정','Not configured')
    const names={worker:t('작업 확인','Worker'),backup:t('백업','Backup'),mail:t('메일','Mail'),ai:'AI'}
    const results={ok:t('정상','OK'),error:t('오류','Error'),no_matches:t('후보 없음','No matches')}
    const events=Object.entries(data.events).map(([k,v])=>names[k]+' · '+results[v.result]+' · '+v.updated_at+' UTC')
    if(!data.events.worker || Date.parse(data.server_time.replace(' ','T')+'Z')-Date.parse(data.events.worker.updated_at.replace(' ','T')+'Z')>180000)
      events.push(t('백그라운드 작업 상태를 확인하세요.','Check the background worker.'))
    output.textContent=['AI · '+state(data.ai_configured),'SMTP · '+state(data.mail_enabled),
      t('발송 대기 ','Queued ')+data.pending+' / '+t('실패 ','failed ')+data.failed,...events].join('\n')
  }catch{output.textContent=t('상태 조회 실패','Status unavailable')}
}
if(admin)setInterval(monitor,60000)
document.querySelector('main').hidden=false
const party=p=>label(p==='client'?'의뢰인':'후보사')
async function request(path,body,method='POST'){
  const response=await authenticated('/api'+path,body?{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})
  const data=await response.json()
  if(!response.ok)throw Error(data.error)
  return data
}
function mapPanel(c,path){
  const maps=c.maps
  return `<section class="map-panel">
    <p>${esc(c.address)||t('주소 미등록 · 회사명으로 검색합니다.','No address yet. Search by company name.')}</p>
    <nav>
      ${maps.embed?`<button type="button" data-map="${c.id}" aria-expanded="false">${t('지도 보기','Show map')}</button>`:''}
      <a href="${esc(maps.search)}" target="_blank" rel="noreferrer">${t('Google 지도','Google Maps')} ↗</a>
      ${maps.directions?`<a href="${esc(maps.directions)}" target="_blank" rel="noreferrer">${t('길찾기','Directions')} ↗</a>`:''}
    </nav>
    ${admin?`<details><summary>${t('위치 편집','Edit location')}</summary>
      <form data-path="${path}/location" data-method="PUT">
        <input name="address" maxlength="400" placeholder="${t('회사 주소','Company address')}" value="${esc(c.address)}">
        <input name="map_embed" placeholder="${t('지도 퍼가기 HTML 또는 주소 (선택)','Embed HTML or URL (optional)')}" value="${esc(c.map_embed)}">
        <small>${t('Google 지도에서 공유 → 지도 퍼가기 → HTML 복사','In Google Maps, choose Share → Embed a map → Copy HTML.')}</small>
        <button>${t('위치 저장','Save location')}</button>
      </form></details>`:''}
  </section>`
}

function bindMaps(rows){
  for(const button of root.querySelectorAll('[data-map]')){
    const company=rows.find(c=>c.id===Number(button.dataset.map))
    const panel=button.closest('section')
    button.onclick=()=>{
      const frame=panel.querySelector('iframe')
      if(frame)frame.remove()
      else{
        const map=document.createElement('iframe')
        map.title=company.name+t(' 위치',' location')
        map.referrerPolicy='strict-origin-when-cross-origin'
        map.allowFullscreen=true
        map.src=company.maps.embed
        panel.querySelector('nav').after(map)
      }
      button.setAttribute('aria-expanded',String(!frame))
      button.textContent=frame?t('지도 보기','Show map'):t('지도 닫기','Hide map')
    }
  }
}
function card(c){
  const path='/candidates/'+c.id
  const intro=c.introduction
  return `<article><small>${esc(c.domain)}</small><h2>${esc(c.name)}</h2>
  ${mapPanel(c,path)}
  <strong>${esc(label(c.verdict||'미평가'))}</strong> ${esc(c.reason||'')}
  ${c.analysis?`<section class="analysis">
  <strong>AI · ${c.analysis.priority?t('우선 검토','Shortlist for review'):t('추가 확인','Further checks needed')}</strong>
  <p>${esc(c.analysis.fit)}</p><p>${t('주의점','Risk')} · ${esc(c.analysis.risk)}</p>
  <p>${t('후속 질문','Follow-up')} · ${esc(c.analysis.question)}</p>
  <small>${c.reviewed_at?t('관리자 검토 완료','Reviewed by administrator'):t('검토 전 · 인용 도메인만 대조됨','Pending review · citation domains matched only')}</small></section>`:''}
  <h3>조사 근거</h3>
  ${c.evidence.map(e=>`<p><a href="${esc(e.url)}" target="_blank" rel="noreferrer">${e.checked_at} ↗</a> ${esc(e.finding)}</p>`).join('')||t('미확인','No sources yet')}
  <details><summary>근거 추가</summary><form data-path="${path}/evidence">
  <input type="url" name="url" placeholder="출처 URL" required><input type="date" name="checked_at" aria-label="확인일" required><input name="finding" placeholder="확인 내용" required><button>근거 저장</button></form></details>
  <details><summary>평가 작성</summary><form data-path="${path}/assessment" data-method="PUT">
  ${c.analysis?`<label><input type="checkbox" name="verified" value="true" required> ${t('출처와 기업 정보를 직접 확인했습니다.','I checked the sources and company details.')}</label>`:''}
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
monitor()
document.querySelector('#logout').textContent=account.username+' · '+t('로그아웃','Sign out')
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
  panel.querySelectorAll('input').forEach((input,i)=>input.placeholder=service.fields[i]||t('완료 알림 신청 이메일 (선택)','Email for report notification (optional)'))
  const email=panel.querySelector('[name=notify_email]')
  email.hidden=email.disabled=!mail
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
    const stages={received:t('접수','Received'),researching:t('조사 중','In progress'),ready:t('조사 완료 · 고객 공개','Completed · Shared')}
    const stage=stages[current.stage]
    const values=Array.from(root.querySelectorAll('input,select'),el=>el.type==='checkbox'?el.checked:el.value)
    const opened=Array.from(root.querySelectorAll('details'),el=>el.open)
    root.innerHTML=`<label>${t('의뢰 선택','Select a request')}　<select id="pick">${list.map(r=>`<option value="${r.id}" ${current.id===r.id?'selected':''}>#${r.id} · ${esc(r.product)} / ${esc(r.country)}</option>`).join('')}</select></label>
    <p>${services.find(s=>s.id===current.service)?.title||t('기존 의뢰','Legacy request')} · ${t('선정 기준','Criteria')}　${esc(current.criteria)}</p>
    <p>${esc(current.product)} / ${esc(current.country)} · ${stage} ${admin?' · '+esc(current.customer||t('기존 의뢰','Legacy request')):''}</p>
    <form data-path="${path}/stage" data-method="PUT"><select name="stage" aria-label="${t('진행 상태','Progress')}">${Object.entries(stages).map(([value,title])=>`<option value="${value}" ${current.stage===value?'selected':''}>${title}</option>`).join('')}</select><button>${t('상태 저장','Save status')}</button></form>
    <form data-path="${path}/candidates"><input name="name" placeholder="후보 회사명" required><input name="domain" placeholder="회사 도메인" required><input name="address" maxlength="400" placeholder="${t('회사 주소 (선택)','Company address (optional)')}"><button>후보 추가</button></form>
    <h2>${t('후보 비교','Compare candidates')} · ${rows.length}</h2><div>${rows.map(card).join('')||t('비교할 후보를 추가하세요.','Add a candidate to start comparing.')}</div>`
    if(current.stage==='ready'){
      const link=document.createElement('a')
      link.href='/api'+path+'/report?language='+lang
      link.textContent=t('조사 보고서 열기 ↗','Open research report ↗')
      link.target='_blank'
      link.rel='noopener'
      link.className='report-link'
      root.querySelector('h2').before(link)
      root.querySelectorAll('form[data-path$="/candidates"],form[data-path$="/assessment"],form[data-path$="/evidence"],form[data-path$="/location"]').forEach(f=>(f.closest('details')||f).remove())
    }else if(admin){
      const search=document.createElement('button')
      search.type='button'
      search.textContent=t('AI 거래처 발굴','Find partners with AI')
      search.onclick=async()=>{
        if(!confirm(t('품목·국가·선정 기준을 OpenAI 웹 검색에 전송합니다. 개인정보나 기밀이 없는지 확인하세요. API 요금이 발생할 수 있습니다.','Send product, country and criteria to OpenAI web search? Remove confidential or personal details first. API charges may apply.')))return
        search.disabled=true
        status.textContent=t('출처를 조사하고 있습니다…','Researching sources…')
        try{
          const result=await request(path+'/discover',{language:lang,confirmed:true})
          await render(current.id)
          status.textContent=t('신규 후보 ','New candidates ')+result.added+t(' · 중복 ',' · Duplicates ')+result.duplicates
        }catch(e){status.textContent=errorText(e.message)}
        finally{search.disabled=false;monitor()}
      }
      root.querySelector('form[data-path$="/stage"]').after(search)
    }
    if(!admin){
      root.querySelectorAll('details,form').forEach(el=>el.remove())
      if(!rows.length)root.querySelector('div').textContent=t('공개된 조사 결과가 없습니다.','No published results yet.')
    }
    if(rows.length){
      const print=document.createElement('button')
      print.type='button'
      print.textContent=t('비교표 인쇄 / PDF 저장','Print / Save as PDF')
      print.onclick=()=>window.print()
      root.querySelector('h2').before(print)
    }
    localizeForm(root)
    bindMaps(rows)
    attachSpeech(root)
    if(preserve){
      root.querySelectorAll('input,select').forEach((el,i)=>{el[el.type==='checkbox'?'checked':'value']=values[i]})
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
    if(body.map_embed){
      const match=body.map_embed.match(/<iframe\b[^>]*?\ssrc\s*=\s*["']([^"']+)["']/i)
      if(match)body.map_embed=match[1]
    }
    if(f.dataset.path==='/requests')body.service=service.id
    const result=await request(f.dataset.path,body,f.dataset.method)
    f.reset()
    await render(f.dataset.path==='/requests'?result.id:location.hash.slice(1))
  }catch(err){error=err.message;status.textContent=errorText(error);status.scrollIntoView()}
  finally{submit.disabled=false}
}
render(location.hash.slice(1))

