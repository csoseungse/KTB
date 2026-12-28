const key='ktb.ui'
export let lang='ko'
try { if(localStorage.getItem(key)==='en') lang='en' } catch {}
export const t=(ko,en)=>lang==='en'?en:ko

export function setupLanguage(update){
  const header=document.querySelector('header')
  const select=document.createElement('select')
  select.id='ui-language'
  select.innerHTML='<option lang="ko" value="ko">한국어</option><option lang="en" value="en">English</option>'
  header.append(select)
  function apply(){
    document.documentElement.lang=lang
    select.value=lang
    select.setAttribute('aria-label',t('화면 언어','Interface language'))
    update()
  }
  select.onchange=()=>{
    lang=select.value
    try{localStorage.setItem(key,lang)}catch{}
    apply()
  }
  window.addEventListener('pageshow',e=>{
    if(!e.persisted)return
    try{lang=localStorage.getItem(key)==='en'?'en':'ko'}catch{}
    apply()
  })
  apply()
}

const errors={
  '메일 알림이 비활성 상태입니다.':'Email notifications are disabled.',
  'AI 설정을 확인하세요.':'Check your AI configuration.',
  '이미 조사 중입니다.':'Research is already running.',
  'AI 검색 실패. 모델과 연결을 확인하세요.':'AI search failed. Check your model and network.',
  '수정 전 조사 중으로 변경하세요.':'Switch to In progress before editing.',
  'AI 후보의 출처를 확인하고 평가를 저장하세요.':'Verify sources and save an assessment for each AI candidate.',
  '아이디 또는 비밀번호를 확인하세요.':'Check your ID and password.',
  '사용할 수 없는 아이디입니다.':'This ID is unavailable.',
  '잠시 후 다시 시도하세요.':'Please try again in a minute.',
  '로그인이 필요합니다.':'Please sign in.',
  '이미 등록된 도메인입니다.':'This domain is already registered for this request.',
  '대상이 없습니다.':'Record not found.',
  '접근 제한':'Access denied.',
  '입력값을 확인하세요.':'Check the values you entered.',
  '요청이 너무 큽니다.':'The request is too large.',
  'JSON 오류':'Invalid JSON.',
  'application/json 필요':'Expected JSON.',
  'audio/webm 필요':'Expected WebM audio.',
  '녹음 용량 초과':'The recording is too large.',
  'WebM 녹음이 필요합니다.':'Use a WebM recording.',
  '로컬 음성 모델이 없습니다. START.md를 확인하세요.':'Local speech model missing. See START.md.',
  '이전 음성을 처리 중입니다.':'The previous recording is still being processed.',
  '녹음 시간이 너무 깁니다.':'The recording is too long.',
  '녹음을 확인하세요.':'Check the recording.',
  '로컬 모델 실행 실패. 설치 상태를 확인하세요.':'Local speech recognition failed. Check the installation.'
}
export function errorText(message){
  return Object.hasOwn(errors,message)?t(message,errors[message]):t('요청을 처리하지 못했습니다. 다시 시도하세요.','Request failed. Please try again.')
}
