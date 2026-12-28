import {t} from './locale.js'

function login(){
  document.body.hidden=true
  location.replace('/login.html'+location.search+location.hash)
}

export async function authenticated(path,options){
  const response=await fetch(path,options)
  if(response.status===401){login();throw Error('로그인이 필요합니다.')}
  return response
}

export async function session(){
  const response=await authenticated('/api/auth/me')
  if(!response.ok)throw Error('Session check failed')
  const account=await response.json()
  const logout=document.querySelector('#logout')
  logout.onclick=async()=>{
    const response=await fetch('/api/auth/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
    if(response.ok){
      channel?.postMessage('logout')
      location.replace('/')
    }else alert(t('로그아웃 실패','Sign out failed'))
  }
  const channel='BroadcastChannel' in window?new BroadcastChannel('ktb-session'):null
  if(channel)channel.onmessage=()=>location.reload()
  window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()})
  return account
}
