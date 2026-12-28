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
    button.textContent='음성'
    button.setAttribute('aria-label',input.placeholder+' 음성 입력')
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
    else hint.textContent='진행 중인 음성 입력을 먼저 종료하세요.'
    return
  }
  const job={input,button,hint,locale:language.value}
  const options={langs:[job.locale],processLocally:true}
  language.disabled=true
  active=job
  hint.textContent='기기 내 인식 확인 중…'
  try{
    let state
    if(Engine?.available && 'processLocally' in Engine.prototype){
      try{state=await Engine.available(options)}catch{}
    }
    if(state==='downloadable' && Engine.install && confirm('기기 내 인식용 '+language.selectedOptions[0].text+' 팩을 다운로드할까요?')){
      if(await Engine.install(options)) state=await Engine.available(options)
    }
    if(job.cancelled)return
    const text=state==='available'?await native(job):await whisper(job)
    if(job.cancelled || !input.isConnected)return
    if(!text.trim()) throw Error('인식된 음성이 없습니다.')
    input.value=[input.value.trim(),text.trim()].filter(Boolean).join(' ')
    input.dispatchEvent(new Event('input',{bubbles:true}))
    hint.textContent='인식 결과를 확인하세요.'
    input.focus()
  }catch(e){
    hint.textContent=e.name==='NotAllowedError'?'마이크 권한을 허용하세요.':e.message
  }finally{
    button.textContent='음성'
    button.removeAttribute('aria-pressed')
    if(job.cancelled)hint.textContent=''
    language.disabled=false
    active=null
  }
}

function listening(job,stop){
  job.button.textContent='중지'
  job.button.setAttribute('aria-pressed','true')
  job.hint.textContent='듣는 중 · 최대 20초'
  const timer=setTimeout(()=>job.stop?.(),20000)
  job.stop=()=>{
    clearTimeout(timer)
    job.stop=null
    job.hint.textContent='인식 중…'
    stop()
  }
  return ()=>{clearTimeout(timer);job.stop=null}
}

function native(job){
  return new Promise((resolve,reject)=>{
    const engine=new Engine()
    engine.lang=job.locale
    engine.processLocally=true
    if(engine.processLocally!==true) return reject(Error('기기 내 인식을 사용할 수 없습니다.'))
    let text='',done=()=>{}
    engine.onresult=e=>{text=e.results[0][0].transcript}
    engine.onerror=e=>{done();reject(Error(e.error==='not-allowed'?'마이크 권한을 허용하세요.':'기기 내 인식 실패 · '+e.error))}
    engine.onend=()=>{done();resolve(text)}
    engine.start()
    done=listening(job,()=>job.cancelled?engine.abort():engine.stop())
  })
}

async function whisper(job){
  const status=await fetch('/api/speech')
  if(!(await status.json()).ready)throw Error('선택한 언어의 기기 내 인식 미지원 · START.md에서 로컬 모델 설치 방법을 확인하세요.')
  if(!window.MediaRecorder?.isTypeSupported('audio/webm'))throw Error('WebM 녹음을 지원하는 브라우저가 필요합니다.')
  if(job.cancelled)return ''
  const stream=await navigator.mediaDevices.getUserMedia({audio:true})
  let done,blob
  try{
    if(job.cancelled)return ''
    const recorder=new MediaRecorder(stream,{mimeType:'audio/webm',audioBitsPerSecond:64000})
    blob=await new Promise((resolve,reject)=>{
      const chunks=[]
      recorder.ondataavailable=e=>chunks.push(e.data)
      recorder.onerror=()=>reject(Error('녹음 실패'))
      recorder.onstop=()=>resolve(new Blob(chunks,{type:'audio/webm'}))
      recorder.start()
      done=listening(job,()=>recorder.stop())
    })
  }finally{
    done?.()
    stream.getTracks().forEach(track=>track.stop())
  }
  if(job.cancelled)return ''
  const response=await fetch('/api/speech?language='+job.locale.split('-')[0],{method:'POST',body:blob})
  const data=await response.json()
  if(!response.ok)throw Error(data.error)
  return data.text
}
