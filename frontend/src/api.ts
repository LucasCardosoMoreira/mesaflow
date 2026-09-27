import { QueryClient } from '@tanstack/react-query'
import type { Session } from './types'
export let csrf = ''
export function setSession(s:Session) {csrf=s.csrf}
export const queryClient = new QueryClient({defaultOptions:{queries:{refetchInterval:2000,refetchIntervalInBackground:false,retry:2,retryDelay:n=>Math.min(1000*2**n,8000),refetchOnWindowFocus:true}}})
export async function api<T=any>(path:string,body?:unknown,method=body?'POST':'GET',key?:string):Promise<T> {
  if(method!=='GET'&&!navigator.onLine) throw new Error('Sem conexão. Esta operação exige confirmação do servidor.')
  const response=await fetch('/api'+path,{method,credentials:'same-origin',headers:{'Content-Type':'application/json',...(csrf?{'X-CSRF-Token':csrf}:{}),...(key?{'Idempotency-Key':key}:{})},body:body?JSON.stringify(body):undefined,cache:'no-store'})
  const data=await response.json()
  if(!response.ok) throw new Error(data.error?.message || 'Não foi possível concluir a operação.')
  return data
}
