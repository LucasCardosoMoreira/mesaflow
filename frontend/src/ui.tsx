import * as Dialog from '@radix-ui/react-dialog'
import { X, Check, Clock, AlertCircle, LoaderCircle } from 'lucide-react'
import { useEffect, useId, Children, isValidElement, cloneElement, type ReactNode, type ReactElement } from 'react'
import { statuses } from './types'

export function Modal({title,children,onClose}:{title:string;children:ReactNode;onClose:()=>void}) {return <Dialog.Root open onOpenChange={o=>!o&&onClose()}><Dialog.Portal><Dialog.Overlay className="overlay"/><Dialog.Content className="modal"><Dialog.Title>{title}</Dialog.Title><Dialog.Description className="sr-only">Revise os campos para concluir a ação.</Dialog.Description><Dialog.Close className="icon-button close" aria-label="Fechar"><X size={20}/></Dialog.Close>{children}</Dialog.Content></Dialog.Portal></Dialog.Root>}
export function Badge({status}:{status:string}) {return <span className={'badge '+status}>{status==='delivered'||status==='ready'||status==='paid'?<Check size={13}/>:status==='cancelled'||status==='failed'?<X size={13}/>:<Clock size={13}/>} {statuses[status]||({paid:'Pago',pending:'Pendente',failed:'Falhou'} as Record<string,string>)[status]||status}</span>}
export function Empty({title,description}:{title:string;description:string}) {return <div className="empty"><div className="empty-icon"><Clock/></div><h3>{title}</h3><p>{description}</p></div>}
export function Loading() {return <div className="empty" role="status"><LoaderCircle className="spin"/>Carregando dados…</div>}
export function ErrorState({error,retry}:{error:Error;retry?:()=>void}) {return <div className="error" role="alert"><AlertCircle size={20}/><span>{error.message}</span>{retry&&<button onClick={retry}>Tentar novamente</button>}</div>}
export function Field({label,error,children}:{label:string;error?:string;children:ReactNode}) {
  const id=useId()
  const fields=Children.map(children,child=>{
    if(!isValidElement(child))return child
    const element=child as ReactElement<{type?:string;id?:string;'aria-describedby'?:string;'aria-invalid'?:boolean}>
    if(typeof element.type!=='string'||!['input','select','textarea'].includes(element.type)||element.props.type==='hidden')return child
    return cloneElement(element,{id,'aria-describedby':error?id+'-error':undefined,'aria-invalid':!!error})
  })
  return <div className="field"><label htmlFor={id}>{label}</label>{fields}{error&&<small id={id+'-error'} className="field-error">{error}</small>}</div>
}
export function useUnsaved(dirty:boolean) {
  useEffect(()=>{
    if(!dirty)return
    const unload=(e:BeforeUnloadEvent)=>{e.preventDefault();e.returnValue=''}
    const navigation=(e:MouseEvent)=>{const anchor=(e.target as HTMLElement).closest('a');if(anchor&&anchor.href!==location.href&&!confirm('Há alterações não salvas. Deseja sair e descartá-las?')){e.preventDefault();e.stopPropagation()}}
    window.addEventListener('beforeunload',unload);document.addEventListener('click',navigation,true)
    return()=>{window.removeEventListener('beforeunload',unload);document.removeEventListener('click',navigation,true)}
  },[dirty])
}
