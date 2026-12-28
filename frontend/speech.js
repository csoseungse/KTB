import {t,errorText} from './locale.js'
import {authenticated} from './session.js'
const selector = ['product','country','criteria','name','finding','reason']
  .map(name => 'input[name="'+name+'"]').join(',')
const Engine = window.SpeechRecognition || window.webkitSpeechRecognition
const language=document.querySelector('#speech-language')
let active

export function attachSpeech(container){
  for(const input of container.querySelectorAll(selector)){
    if(input.closest('.dictation')) continue
    const wrap=document.createElement('span')
    wrap.className='dictation'
    const button=document.createElement('button')
    button.type='button'
    button.dataset.label='음성'
    button.textContent=t('음성','Dictate')
    button.setAttribute('aria-label',t(input.placeholder+' 음성 입력','Dictate '+input.placeholder))
    const hint=document.createElement('small')
    hint.setAttribute('role','status')
    input.before(wrap)
    wrap.append(input,button,hint)
    button.onclick=()=>toggle(input,button,hint)
    input.form.addEventListener('submit',()=>cancel(input),true)
  }
}

function cancel(input){
  if(active && active.input===input){
    active.cancelled=true
    active.stop?.()
  }
}
window.addEventListener('pagehide',()=>cancel(active?.input))
new MutationObserver(()=>{
  if(active && !active.input.isConnected) cancel(active.input)
}).observe(document.body,{childList:true,subtree:true})

async function toggle(input,button,hint){
  if(active){
    if(active.input===input) active.stop?.()
    else hint.textContent=t('진행 중인 음성 입력을 먼저 종료하세요.','Stop the current recording first.')
    return
  }
  const job={input,button,hint,locale:language.value}
  const options={langs:[job.locale],processLocally:true}
  language.disabled=true
  document.querySelector('#ui-language').disabled=true
  active=job
  hint.textContent=t('기기 내 인식 확인 중…','Checking on-device recognition…')
  try{
    let state
    if(Engine?.available && 'processLocally' in Engine.prototype){
      try{state=await Engine.available(options)}catch{}
    }
    const pack=language.selectedOptions[0].text
    if(state==='downloadable' && Engine.install && confirm(t('기기 내 인식용 '+pack+' 팩을 다운로드할까요?','Download the '+pack+' language pack for on-device recognition?'))){
      if(await Engine.install(options)) state=await Engine.available(options)
    }
    if(job.cancelled)return
    const text=state==='available'?await native(job):await whisper(job)
    if(job.cancelled || !input.isConnected)return
    if(!text.trim()) throw Error(t('인식된 음성이 없습니다.','No speech detected.'))
    input.value=[input.value.trim(),text.trim()].filter(Boolean).join(' ')
    input.dispatchEvent(new Event('input',{bubbles:true}))
    hint.textContent=t('인식 결과를 확인하세요.','Review the transcript before saving.')
    input.focus()
  }catch(e){
    hint.textContent=e.name==='NotAllowedError'?t('마이크 권한을 허용하세요.','Allow microphone access.'):e.name==='Error'?e.message:t('음성 입력 실패','Dictation failed.')
  }finally{
    button.textContent=t('음성','Dictate')
    button.removeAttribute('aria-pressed')
    if(job.cancelled)hint.textContent=''
    language.disabled=false
    document.querySelector('#ui-language').disabled=false
    active=null
  }
}

function listening(job,stop){
  job.button.textContent=t('중지','Stop')
  job.button.setAttribute('aria-pressed','true')
  job.hint.textContent=t('듣는 중 · 최대 20초','Listening · up to 20 seconds')
  const timer=setTimeout(()=>job.stop?.(),20000)
  job.stop=()=>{
    clearTimeout(timer)
    job.stop=null
    job.hint.textContent=t('인식 중…','Transcribing…')
    stop()
  }
  return ()=>{clearTimeout(timer);job.stop=null}
}

function native(job){
  return new Promise((resolve,reject)=>{
    const engine=new Engine()
    engine.lang=job.locale
    engine.processLocally=true
    if(engine.processLocally!==true) return reject(Error(t('기기 내 인식을 사용할 수 없습니다.','On-device recognition is unavailable.')))
    let text='',done=()=>{}
    engine.onresult=e=>{text=e.results[0][0].transcript}
    engine.onerror=e=>{done();reject(Error(e.error==='not-allowed'?t('마이크 권한을 허용하세요.','Allow microphone access.'):t('기기 내 인식 실패 · ','On-device recognition failed · ')+e.error))}
    engine.onend=()=>{done();resolve(text)}
    engine.start()
    done=listening(job,()=>job.cancelled?engine.abort():engine.stop())
  })
}

async function whisper(job){
  const status=await authenticated('/api/speech')
  if(!(await status.json()).ready)throw Error(t('선택한 언어의 기기 내 인식 미지원 · START.md에서 로컬 모델 설치 방법을 확인하세요.','On-device recognition is unavailable for this language. See START.md to install the local model.'))
  if(!window.MediaRecorder?.isTypeSupported('audio/webm'))throw Error(t('WebM 녹음을 지원하는 브라우저가 필요합니다.','Use a browser that supports WebM recording.'))
  if(job.cancelled)return ''
  const stream=await navigator.mediaDevices.getUserMedia({audio:true})
  let done,blob
  try{
    if(job.cancelled)return ''
    const recorder=new MediaRecorder(stream,{mimeType:'audio/webm',audioBitsPerSecond:64000})
    blob=await new Promise((resolve,reject)=>{
      const chunks=[]
      recorder.ondataavailable=e=>chunks.push(e.data)
      recorder.onerror=()=>reject(Error(t('녹음 실패','Recording failed.')))
      recorder.onstop=()=>resolve(new Blob(chunks,{type:'audio/webm'}))
      recorder.start()
      done=listening(job,()=>recorder.stop())
    })
  }finally{
    done?.()
    stream.getTracks().forEach(track=>track.stop())
  }
  if(job.cancelled)return ''
  const response=await authenticated('/api/speech?language='+job.locale.split('-')[0],{method:'POST',body:blob})
  const data=await response.json()
  if(!response.ok)throw Error(errorText(data.error))
  return data.text
}
