import {setupLanguage,t,errorText} from './locale.js'
const form=document.querySelector('form')
const submit=form.querySelector('button')
const toggle=document.querySelector('#switch')
const message=document.querySelector('[role=status]')
let signup=false
function draw(){
  const title=signup?t('고객 회원가입','Create a customer account'):t('로그인','Sign in')
  document.title='KTB · '+title
  document.querySelector('h1').textContent=submit.textContent=title
  document.querySelector('#help').textContent=t('아이디는 영문·숫자와 . _ @ - 조합 3~64자, 비밀번호는 12~128자입니다.','Use 3–64 letters, digits or . _ @ - for your ID and 12–128 characters for your password.')
  const labels=form.querySelectorAll('span')
  labels[0].textContent=t('아이디','User ID')
  labels[1].textContent=t('비밀번호','Password')
  form.elements.password.autocomplete=signup?'new-password':'current-password'
  toggle.textContent=signup?t('로그인으로 돌아가기','Back to sign in'):t('고객 회원가입','Create a customer account')
  message.textContent=''
}
toggle.onclick=()=>{signup=!signup;form.reset();draw()}
setupLanguage(draw)
form.onsubmit=async e=>{
  e.preventDefault()
  submit.disabled=toggle.disabled=true
  try{
    const r=await fetch('/api/auth/'+(signup?'register':'login'),{
      method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(form)))
    })
    if(!r.ok)throw Error((await r.json()).error)
    if('BroadcastChannel' in window)new BroadcastChannel('ktb-session').postMessage('changed')
    location.replace('/research.html'+location.search+location.hash)
  }catch(err){message.textContent=errorText(err.message)}
  finally{submit.disabled=toggle.disabled=false}
}
