import assert from 'node:assert/strict'
import {localizedServices} from '../../frontend/services.js'
import {errorText} from '../../frontend/locale.js'
import {label,localizeForm} from '../../frontend/localize-form.js'

const memory=new Map()
globalThis.localStorage={setItem:(key,value)=>memory.set(key,value)}
const listeners={}
let selector
const elements=new Map()
function element(id){
  if(!elements.has(id))elements.set(id,{
    textContent:'한국어',setAttribute(){},focus(){},append(el){selector=el},
    querySelector:element
  })
  return elements.get(id)
}
globalThis.window={addEventListener:(name,fn)=>listeners[name]=fn,scrollTo(){}}
globalThis.document={documentElement:{},querySelector:element,createElement:()=>element('select')}
globalThis.location={hash:''}
await import('../../frontend/home.js')
for(const language of ['en','ko']){
  selector.value=language
  selector.onchange()
  assert.equal(memory.get('ktb.ui'),language)
  assert.equal(document.documentElement.lang,language)
  const services=localizedServices()
  assert.equal(services.length,5)
  for(const service of services){
    location.hash='#'+service.id
    listeners.hashchange()
    const html=element('#detail').innerHTML
    assert.ok(html.includes('/research.html?service='+service.id))
    assert.ok(html.includes(service.example))
    assert.equal(/[가-힣]/.test(html),language==='ko')
    assert.ok(element('#services').innerHTML.includes(service.title))
    for(const field of service.fields)assert.ok(html.includes(field))
  }
  const option={dataset:{},value:'추천',textContent:'추천'}
  localizeForm({querySelectorAll:query=>query.includes('summary')?[option]:[]})
  assert.equal(option.value,'추천')
  assert.equal(option.textContent,language==='en'?'Recommended':'추천')
  assert.equal(label('동의'),language==='en'?'Approved':'동의')
  assert.equal(/[가-힣]/.test(errorText('이미 등록된 도메인입니다.')),language==='ko')
}
console.log('PASS: five service routes in both languages, persistence, verdict values, consent and errors')
