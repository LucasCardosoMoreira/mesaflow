import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { Armchair, ArrowRight, ChefHat, ClipboardList, Clock, ShoppingBag, Store, Wallet } from 'lucide-react'
import { api } from './api'
import { useApp } from './App'
import { CartPage, MenuPage, Sync } from './Client'
import { Badge, Empty, ErrorState, Loading } from './ui'
import { money, modes, time, type Order, type Tab } from './types'

type Table = { id: string; number: number; state: string }
async function activeOrders() {
  const groups = await Promise.all(['waiting', 'preparing', 'ready', 'delivering'].map(async status => {
    const orders: Order[] = []
    let page = 1
    while (true) {
      const data = await api<{ items: Order[]; total: number }>(`/orders?status=${status}&page=${page}&limit=100`)
      orders.push(...data.items)
      if (orders.length >= data.total) return orders
      page++
    }
  }))
  return groups.flat().sort((a, b) => a.created_at.localeCompare(b.created_at))
}

export function WorkspaceHome() {
  const { session } = useApp()
  const [now, setNow] = useState(() => new Date())
  useEffect(() => { const timer = setInterval(() => setNow(new Date()), 60000); return () => clearInterval(timer) }, [])
  const q = useQuery({ queryKey: ['workspace'], queryFn: async () => {
    const [tables, orders, tabs] = await Promise.all([api<Table[]>('/tables'), activeOrders(), api<Tab[]>('/tabs')])
    return { tables, orders, tabs }
  } })
  const data = q.data
  const pending = data?.tabs.filter(t => Number(t.balance) > 0) || []
  const work = data?.orders.filter(o => ['waiting', 'preparing'].includes(o.status)) || []
  const attention = data?.orders.filter(o => o.status === 'ready' || (o.status === 'waiting' && Date.now() - Date.parse(o.created_at) >= 15 * 60000)).slice(0, 6) || []
  return <div className="workspace-home">
    <section className="shift-card"><span className="workspace-icon"><Store size={24}/></span><div><h1>Início do atendimento</h1><p>{new Intl.DateTimeFormat('pt-BR', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'America/Sao_Paulo' }).format(now)}</p></div><div className="shift-sync"><Sync updated={q.dataUpdatedAt} error={q.error}/><strong>{time(now.toISOString())}</strong></div></section>
    <Link className="new-order-banner" to="/app/novo"><span className="banner-icon"><ShoppingBag size={38}/></span><div><span>ATENDIMENTO RÁPIDO</span><h2>Novo pedido</h2><p>Escolha os itens, identifique o cliente e envie à cozinha.</p></div><span className="banner-action">Começar pedido <ArrowRight size={20}/></span></Link>
    {q.isPending ? <Loading/> : q.error ? <ErrorState error={q.error} retry={() => q.refetch()}/> : <>
      <div className="workspace-shortcuts">
        <article className="workspace-card"><span className="workspace-icon"><Armchair size={24}/></span><h2>Mesas e contas</h2><p>Acompanhe o salão e as comandas.</p><div className="shortcut-numbers">{[['Ocupadas', data?.tables.filter(t => t.state === 'occupied').length], ['Livres', data?.tables.filter(t => t.state === 'free').length], ['A pagar', data?.tables.filter(t => t.state === 'payment').length]].map(([label, value]) => <div key={label}><strong>{value}</strong><span>{label}</span></div>)}</div><Link className="button secondary full" to="/app/mesas">Ver mapa de mesas <ArrowRight size={17}/></Link></article>
        <article className="workspace-card"><span className="workspace-icon orange"><ChefHat size={24}/></span><h2>Fila de preparo</h2><p>Pedidos da espera até ficarem prontos.</p><div className="shortcut-numbers"><div><strong>{work.length}</strong><span>Em andamento</span></div><div><strong>{data?.orders.filter(o => o.status === 'ready').length}</strong><span>Prontos</span></div></div><Link className="button secondary full" to={session?.role === 'manager' ? '/app/cozinha' : '/app/pedidos'}>{session?.role === 'manager' ? 'Abrir cozinha' : 'Acompanhar pedidos'} <ArrowRight size={17}/></Link></article>
        <article className="workspace-card"><span className="workspace-icon green"><Wallet size={24}/></span><h2>Receber pagamento</h2><p>Confira a conta antes de receber.</p><div className="shortcut-numbers"><div><strong>{pending.length}</strong><span>Contas com saldo</span></div><div><strong className="amount">{money(pending.reduce((sum, t) => sum + Number(t.balance), 0))}</strong><span>A receber</span></div></div><Link className="button success full" to="/app/caixa">Abrir caixa <ArrowRight size={17}/></Link></article>
      </div>
      <div className="workspace-section-title"><h2>Atenção no atendimento</h2><span>{attention.length} pedido(s)</span></div>
      <section className="attention-list" aria-label="Pedidos que precisam de atenção">{attention.length ? attention.map(o => <article className="attention-row" key={o.id}><div className="attention-number"><strong>#{o.number}</strong><span>{o.table_number ? `Mesa ${o.table_number}` : modes[o.mode]}</span></div><div className="attention-description"><Badge status={o.status}/><strong>{o.items.map(i => `${i.quantity}× ${i.name}`).join(', ')}</strong><p>{o.name} · {time(o.created_at)}{o.items.some(i => i.notes) ? ' · Possui observações' : ''}</p></div><strong>{money(o.total)}</strong><Link className="button secondary small" to="/app/pedidos">Ver pedido <ArrowRight size={16}/></Link></article>) : <Empty title="Tudo em dia no atendimento" description="Pedidos prontos e pedidos em espera há 15 minutos aparecem aqui."/>}</section>
      <p className="workspace-footnote">Indicadores das comandas abertas e dos pedidos ativos. {session?.demo && 'Dados fictícios de demonstração.'}</p>
    </>}
  </div>
}

export function NewOrderPage() {
  const { cart, setCart } = useApp()
  const [params] = useSearchParams()
  const draft = useRef<HTMLElement>(null)
  return <div className="order-workspace">
    <div className="section-heading"><div><span className="eyebrow">ATENDIMENTO RÁPIDO</span><h1>Novo pedido</h1><p>Escolha os produtos e confira a comanda ao lado.</p></div><Link className="button secondary" to="/app/mesas"><Armchair size={18}/>Mesas e contas</Link></div>
    <div className="order-context"><span className="workspace-icon"><ClipboardList size={22}/></span><div><strong>{params.get('table') ? 'Pedido vinculado a uma mesa' : 'Mesa, retirada ou entrega'}</strong><p>{params.get('table') ? 'A mesa já está selecionada na identificação do pedido.' : 'Informe a modalidade e o cliente antes de confirmar.'}</p></div><span className="draft-label"><Clock size={16}/>Rascunho local</span></div>
    <div className="order-workspace-grid"><section className="order-catalog" aria-label="Produtos para adicionar"><MenuPage operational/></section><aside ref={draft} tabIndex={-1} className="order-draft" aria-label="Comanda do novo pedido"><div className="draft-heading"><h2>Comanda do pedido</h2>{cart.length > 0 && <button className="button ghost small" onClick={() => { if (confirm('Limpar todos os itens deste rascunho?')) setCart([]) }}>Limpar</button>}</div>{cart.length ? <CartPage operational compact/> : <div className="draft-empty"><ShoppingBag size={36}/><h3>Comece pelos produtos</h3><p>Toque em Adicionar. Os itens e o total aparecem aqui.</p><span>A confirmação acontece somente após o envio ao servidor.</span></div>}</aside></div>
    {cart.length > 0 && <button className="button mobile-draft-link" onClick={() => { draft.current?.scrollIntoView({ block: 'start' }); draft.current?.focus({ preventScroll: true }) }}><ShoppingBag size={18}/><span>Ver comanda · {cart.reduce((sum, item) => sum + item.quantity, 0)} itens</span><strong>{money(cart.reduce((sum, item) => sum + Number(item.price) * item.quantity, 0))}</strong></button>}
  </div>
}
