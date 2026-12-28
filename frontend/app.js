const root=document.querySelector('#workspace'),status=document.querySelector('[role=status]')
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('"','&quot;')
const party={client:'의뢰인',candidate:'후보사'}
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
  <strong>${c.verdict||'미평가'}</strong> ${esc(c.reason||'')}
  <h3>조사 근거</h3>
  ${c.evidence.map(e=>`<p><a href="${esc(e.url)}" target="_blank" rel="noreferrer">${e.checked_at} ↗</a> ${esc(e.finding)}</p>`).join('')||'미확인'}
  <details><summary>근거 추가</summary><form data-path="${path}/evidence">
  <input type="url" name="url" placeholder="출처 URL" required><input type="date" name="checked_at" aria-label="확인일" required><input name="finding" placeholder="확인 내용" required><button>근거 저장</button></form></details>
  <details><summary>평가 작성</summary><form data-path="${path}/assessment" data-method="PUT">
  <select name="verdict" aria-label="평가">${['보류','추천','제외'].map(v=>`<option ${v===c.verdict?'selected':''}>${v}</option>`).join('')}</select>
  <input name="reason" placeholder="판단 사유" value="${esc(c.reason||'')}" required><button>평가 저장</button></form></details>
  <h3>연락처 소개</h3><strong>${intro.allowed?'소개 가능':'차단 · '+intro.missing.map(p=>party[p]).join(', ')+' 동의 필요'}</strong>
  <details><summary>동의 이력 및 기록</summary>
  ${c.history.filter(h=>h.scope==='contact').map(h=>`<p>${h.recorded_at} UTC · ${party[h.party]} ${h.status==='approved'?'동의':'철회'}</p>`).join('')}
  <form data-path="${path}/consents"><input type="hidden" name="scope" value="contact">
  <select name="party" required aria-label="당사자"><option value="">당사자 선택</option><option value="client">의뢰인</option><option value="candidate">후보사</option></select>
  <select name="status" required aria-label="동의 상태"><option value="">상태 선택</option><option value="approved">동의</option><option value="revoked">철회</option></select><button>기록 추가</button></form></details></article>`
}
import {attachSpeech} from './speech.js'
attachSpeech(document)
async function render(id){
  status.textContent='불러오는 중…'
  root.inert=true
  try{
    const list=await request('/requests')
    const current=list.find(r=>r.id===Number(id))||list[0]
    if(!current){status.textContent='첫 의뢰를 등록하세요.';return}
    const path='/requests/'+current.id
    const rows=await request(path+'/comparison')
    history.replaceState(null,'','#'+current.id)
    document.querySelector('#new').open=false
    root.innerHTML=`<label>의뢰 선택　<select id="pick">${list.map(r=>`<option value="${r.id}" ${current.id===r.id?'selected':''}>#${r.id} · ${esc(r.product)} / ${esc(r.country)}</option>`).join('')}</select></label>
    <p>선정 기준　${esc(current.criteria)}</p>
    <form data-path="${path}/candidates"><input name="name" placeholder="후보 회사명" required><input name="domain" placeholder="회사 도메인" required><button>후보 추가</button></form>
    <h2>후보 비교 · ${rows.length}</h2><div>${rows.map(card).join('')||'비교할 후보를 추가하세요.'}</div>`
    attachSpeech(root)
    root.querySelector('#pick').onchange=e=>render(e.target.value)
    status.textContent=''
  }catch(e){status.textContent=e.message+' · 새로고침 후 다시 시도하세요.'}
  finally{root.inert=false}
}
document.onsubmit=async e=>{
  e.preventDefault()
  const f=e.target
  f.querySelector('button').disabled=true
  try{
    const result=await request(f.dataset.path,Object.fromEntries(new FormData(f)),f.dataset.method)
    f.reset()
    await render(f.dataset.path==='/requests'?result.id:location.hash.slice(1))
  }catch(err){status.textContent=err.message;status.scrollIntoView()}
  finally{f.querySelector('button').disabled=false}
}
render(location.hash.slice(1))

