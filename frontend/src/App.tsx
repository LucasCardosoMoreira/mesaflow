import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { NavLink, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { useQuery, useMutation } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import { Utensils, ShoppingBag, ClipboardList, LayoutDashboard, ChefHat, Armchair, Wallet, Package, Users, Truck, BookOpen, History, Plug, LogOut, Menu as MenuIcon, Search, ArrowRight, WifiOff, RefreshCw, Download, X } from 'lucide-react'
import { useRegisterSW } from 'virtual:pwa-register/react'
import { api, queryClient, setSession } from './api'
import { roles, type Session, type CartItem, type Role } from './types'
import { Field, Loading } from './ui'
import { MenuPage, CartPage, OrdersPage } from './Client'
import { KitchenPage, TablesPage, CashPage, HistoryPage } from './Operations'
import { DashboardPage, AdminPage, AuditPage, IntegrationsPage } from './Admin'
import { WorkspaceHome, NewOrderPage } from './Workspace'

type Context = {session:Session|null;cart:CartItem[];setCart:(items:CartItem[])=>void;notify:(message:string)=>void;refresh:()=>void;editing:string|null;setEditing:(id:string|null)=>void}
const Context = createContext<Context>(null!)
export const useApp = () => useContext(Context)
const title = import.meta.env.VITE_APP_NAME || 'MesaFlow'

const navigation:{path:string;label:string;icon:typeof Utensils;roles:Role[]}[] = [
  {path:'/app',label:'Início',icon:LayoutDashboard,roles:['manager','service']},
  {path:'/app/novo',label:'Novo pedido',icon:ShoppingBag,roles:['manager','service']},
  {path:'/app/mesas',label:'Mesas e comandas',icon:Armchair,roles:['manager','service']},
  {path:'/app/pedidos',label:'Pedidos',icon:ClipboardList,roles:['manager','service']},
  {path:'/app/cozinha',label:'Cozinha',icon:ChefHat,roles:['manager','kitchen']},
  {path:'/app/caixa',label:'Caixa',icon:Wallet,roles:['manager','service']},
  {path:'/app/gestao',label:'Visão geral da gestão',icon:LayoutDashboard,roles:['manager']},
  {path:'/app/products',label:'Produtos',icon:Utensils,roles:['manager']},
  {path:'/app/categories',label:'Categorias',icon:BookOpen,roles:['manager']},
  {path:'/app/ingredients',label:'Estoque e insumos',icon:Package,roles:['manager','stock']},
  {path:'/app/suppliers',label:'Fornecedores',icon:Truck,roles:['manager','stock']},
  {path:'/app/employees',label:'Funcionários',icon:Users,roles:['manager']},
  {path:'/app/auditoria',label:'Auditoria',icon:History,roles:['manager']},
  {path:'/app/integracoes',label:'Integrações',icon:Plug,roles:['manager']}
]

function Guard({allowed,children}:{allowed:Role[];children:ReactNode}) {
  const {session}=useApp()
  if(!session)return <Loading/>
  return session&&allowed.includes(session.role)?children:<Navigate to="/login" replace/>
}

export default function App() {
  const location=useLocation(), navigate=useNavigate()
  const [cart,setCartState]=useState<CartItem[]>(()=>{try{return JSON.parse(localStorage.getItem('mesaflow-cart')||'[]')}catch{return []}})
  const [editing,setEditing]=useState<string|null>(null),[toast,setToast]=useState(''),[sidebar,setSidebar]=useState(false),[online,setOnline]=useState(navigator.onLine)
  const sessionQuery=useQuery<Session>({queryKey:['session'],queryFn:async()=>{let s:Session;try{s=await api('/session')}catch{s=await api('/session/guest',{})}setSession(s);return s},refetchInterval:false,retry:1})
  const session=sessionQuery.data||null
  const refresh=()=>{queryClient.invalidateQueries()}
  const setCart=(items:CartItem[])=>{setCartState(items);localStorage.setItem('mesaflow-cart',JSON.stringify(items))}
  const {needRefresh:[needRefresh],updateServiceWorker}=useRegisterSW()
  const [install,setInstall]=useState<any>(null)
  useEffect(()=>{const f=(e:Event)=>{e.preventDefault();setInstall(e)};window.addEventListener('beforeinstallprompt',f);return()=>window.removeEventListener('beforeinstallprompt',f)},[])
  useEffect(()=>{const f=()=>setOnline(navigator.onLine);window.addEventListener('online',f);window.addEventListener('offline',f);return()=>{window.removeEventListener('online',f);window.removeEventListener('offline',f)}},[])
  useEffect(()=>{if(toast){const timer=setTimeout(()=>setToast(''),5500);return()=>clearTimeout(timer)}},[toast])
  useEffect(()=>{setSidebar(false)},[location.pathname])
  const admin=location.pathname.startsWith('/app'), staff=session&&session.role!=='client'
  const logout=async()=>{try{await api('/auth/logout',{});setCart([]);setEditing(null);sessionStorage.clear();queryClient.clear();setSession({csrf:'',role:'client',name:'',demo:false});await sessionQuery.refetch();navigate('/');setToast('Sessão encerrada e dados privados locais limpos.')}catch(e){setToast((e as Error).message)}}
  const nav=navigation.filter(n=>session&&n.roles.includes(session.role))
  return <Context.Provider value={{session,cart,setCart,notify:setToast,refresh,editing,setEditing}}>
    {admin&&staff?<><aside className={'sidebar '+(sidebar?'opened':'')}><NavLink to="/app" className="brand"><span className="brand-icon"><Utensils size={23}/></span>{title}<span className="brand-dot">.</span></NavLink><p className="nav-caption">OPERAÇÃO DO RESTAURANTE</p><div className={'sidebar-connection '+(!online?'is-offline':'')}><span className="live-dot"/>{online?'Conectado':'Sem conexão'}<span>{session?.demo?'Demonstração':'Operação'}</span></div><nav aria-label="Navegação da equipe">{nav.map(({path,label,icon:Icon})=><NavLink key={path} to={path} end className={({isActive})=>isActive?'active':''}><Icon size={19}/>{label}</NavLink>)}</nav><div className="sidebar-bottom"><span className="avatar">{session!.name[0]}</span><div><strong>{session!.name}</strong><small>{roles[session!.role]}</small></div><button onClick={logout} aria-label="Sair" className="icon-button"><LogOut size={18}/></button></div></aside><div className="admin-shell"><header className="admin-top"><button className="icon-button sidebar-toggle" onClick={()=>setSidebar(!sidebar)} aria-label="Abrir menu"><MenuIcon/></button><div className="breadcrumb">Restaurante <span>/</span> <strong>{nav.find(n=>n.path===location.pathname)?.label||'Novo pedido'}</strong></div><div className="top-actions"><span className="operator-label"><strong>{session?.name}</strong><small>{session?roles[session.role]:''}</small></span><span className="environment-label">{session?.demo?'Demonstração':'Operação ativa'}</span><NavLink className="button small secondary" to="/">Ver cardápio <ArrowRight size={15}/></NavLink></div></header><main className="admin-main"><AppRoutes/></main></div></>:<><header className="client-header"><NavLink to="/" className="brand"><span className="brand-icon"><Utensils size={22}/></span>{title}<span className="brand-dot">.</span></NavLink><nav className="desktop-nav"><NavLink to="/" end>Cardápio</NavLink><NavLink to="/pedidos">Meus pedidos</NavLink></nav><div className="header-actions">{staff?<NavLink to={session?.role==='manager'?'/app':session?.role==='kitchen'?'/app/cozinha':session?.role==='stock'?'/app/ingredients':'/app/mesas'} className="button small secondary">Área de trabalho</NavLink>:<NavLink to="/login" className="staff-link">Acesso da equipe</NavLink>}<NavLink to="/carrinho" className="cart-button"><ShoppingBag size={19}/><span>Carrinho</span><b>{cart.reduce((a,i)=>a+i.quantity,0)}</b></NavLink></div></header><main className="client-main"><AppRoutes/></main><footer className="client-footer"><span className="brand"><Utensils size={18}/>{title}.</span><span>Feito para bons momentos à mesa.</span><span>Protótipo acadêmico • Engenharia de Software</span></footer><nav className="bottom-nav"><NavLink to="/" end><Utensils size={20}/>Cardápio</NavLink><NavLink to="/carrinho"><ShoppingBag size={20}/>Carrinho {cart.length>0&&<b>{cart.length}</b>}</NavLink><NavLink to="/pedidos"><ClipboardList size={20}/>Pedidos</NavLink></nav></>}
    {!online&&<div className="connection-banner"><WifiOff size={17}/>Offline: cardápio e carrinho podem estar desatualizados. Operações exigem conexão.</div>}
    {needRefresh&&<div className="update-banner"><RefreshCw size={17}/> Nova versão disponível <button onClick={()=>updateServiceWorker(true)}>Atualizar agora</button></div>}
    {install&&<button className="install-button" onClick={async()=>{await install.prompt();setInstall(null)}}><Download size={17}/>Instalar aplicativo</button>}
    {toast&&<div className="toast" role="status">{toast}<button className="icon-button" aria-label="Fechar aviso" onClick={()=>setToast('')}><X size={16}/></button></div>}
  </Context.Provider>
}

function AppRoutes() {return <Routes>
  <Route path="/" element={<MenuPage/>}/><Route path="/carrinho" element={<CartPage/>}/><Route path="/pedidos" element={<OrdersPage/>}/><Route path="/login" element={<LoginPage/>}/>
  <Route path="/app" element={<Guard allowed={['manager','service']}><WorkspaceHome/></Guard>}/>
  <Route path="/app/gestao" element={<Guard allowed={['manager']}><DashboardPage/></Guard>}/>
  <Route path="/app/novo" element={<Guard allowed={['manager','service']}><NewOrderPage/></Guard>}/>
  <Route path="/app/checkout" element={<Guard allowed={['manager','service']}><CartPage operational/></Guard>}/>
  <Route path="/app/mesas" element={<Guard allowed={['manager','service']}><TablesPage/></Guard>}/>
  <Route path="/app/cozinha" element={<Guard allowed={['manager','kitchen']}><KitchenPage/></Guard>}/>
  <Route path="/app/pedidos" element={<Guard allowed={['manager','service']}><HistoryPage/></Guard>}/>
  <Route path="/app/caixa" element={<Guard allowed={['manager','service']}><CashPage/></Guard>}/>
  {['products','categories','ingredients','suppliers','employees'].map(r=><Route key={r} path={'/app/'+r} element={<Guard allowed={r==='ingredients'||r==='suppliers'?['manager','stock']:['manager']}><AdminPage key={r} resource={r}/></Guard>}/>) }
  <Route path="/app/auditoria" element={<Guard allowed={['manager']}><AuditPage/></Guard>}/><Route path="/app/integracoes" element={<Guard allowed={['manager']}><IntegrationsPage/></Guard>}/>
  <Route path="*" element={<div className="empty"><h1>Página não encontrada</h1><NavLink to="/">Voltar ao cardápio</NavLink></div>}/>
</Routes>}

const loginSchema=z.object({username:z.string().min(1,'Informe seu usuário.'),password:z.string().min(1,'Informe sua senha.')})
function LoginPage() {
  const {notify,session}=useApp(),navigate=useNavigate()
  const form=useForm<z.infer<typeof loginSchema>>({resolver:zodResolver(loginSchema)})
  const login=useMutation({mutationFn:(values:z.infer<typeof loginSchema>)=>api<Session>('/auth/login',values),onSuccess:s=>{setSession(s);queryClient.setQueryData(['session'],s);notify('Bem-vindo, '+s.name+'.');navigate(s.role==='manager'?'/app/gestao':s.role==='kitchen'?'/app/cozinha':s.role==='stock'?'/app/ingredients':'/app')}})
  return <div className="login-layout"><div className="login-story"><span className="eyebrow">CADA ETAPA, CONECTADA</span><h1>Mais fluidez.<br/>Mais sabor.<br/><em>Mais tempo à mesa.</em></h1><p>Atendimento, cozinha e gestão trabalhando no mesmo ritmo.</p><img src="/images/burger.svg" alt="Hambúrguer artesanal ilustrado"/></div><form className="login-form panel" onSubmit={form.handleSubmit(v=>login.mutate(v))}><span className="eyebrow">ÁREA DA EQUIPE</span><h2>Bom ter você por aqui.</h2><p>Entre para acompanhar a operação.</p><Field label="Usuário" error={form.formState.errors.username?.message}><input autoComplete="username" {...form.register('username')}/></Field><Field label="Senha" error={form.formState.errors.password?.message}><input type="password" autoComplete="current-password" {...form.register('password')}/></Field>{login.error&&<p role="alert" className="field-error">{login.error.message}</p>}<button className="button" disabled={login.isPending||!session}>{login.isPending?'Entrando…':'Entrar na operação'}<ArrowRight size={18}/></button>{session?.demo&&<p className="demo-note">Demonstração: usuários gerente, atendimento, cozinha e estoque. Senhas definidas na configuração do ambiente.</p>}</form></div>
}
