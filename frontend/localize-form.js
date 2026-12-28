import {t} from './locale.js'

// Only translate interface elements. Names, notes and other user data stay untouched.
const labels={
  '조사 근거':'Research sources','근거 추가':'Add a source','출처 URL':'Source URL',
  '확인일':'Date checked','확인 내용':'Findings','근거 저장':'Save source',
  '평가 작성':'Edit assessment','평가':'Assessment','판단 사유':'Reason','평가 저장':'Save assessment',
  '보류':'On hold','추천':'Recommended','제외':'Excluded','미평가':'Not assessed',
  '연락처 소개':'Contact introduction','동의 이력 및 기록':'Consent history and updates',
  '당사자':'Party','당사자 선택':'Select a party','의뢰인':'Client','후보사':'Candidate',
  '동의 상태':'Consent status','상태 선택':'Select status','동의':'Approved','철회':'Withdrawn','기록 추가':'Add record',
  '후보 회사명':'Company name','회사 도메인':'Company domain','후보 추가':'Add candidate',
  '새 의뢰 등록':'New request','의뢰 등록':'Save request','서비스 선택하기 →':'Choose a service →',
  '의뢰 선택':'Select a request','음성':'Dictate','중지':'Stop'
}
export function label(key){
  return Object.hasOwn(labels,key)?t(key,labels[key]):key
}

export function localizeForm(container){
  for(const el of container.querySelectorAll('summary,button,h3,select[name] option,#new a')){
    el.dataset.label ||= el.textContent
    el.textContent=label(el.dataset.label)
  }
  for(const el of container.querySelectorAll('input[placeholder],select[aria-label],input[aria-label]')){
    const attr=el.hasAttribute('placeholder')?'placeholder':'aria-label'
    const text=el.getAttribute(attr)
    if(Object.hasOwn(labels,text))el.dataset.original=text
    if(el.dataset.original)el.setAttribute(attr,label(el.dataset.original))
  }
  for(const wrap of container.querySelectorAll('.dictation')){
    const name=wrap.querySelector('input').placeholder
    wrap.querySelector('button').setAttribute('aria-label',t(name+' 음성 입력','Dictate '+name))
  }
}
