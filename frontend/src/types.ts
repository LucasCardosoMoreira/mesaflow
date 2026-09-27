export type Role = 'client' | 'manager' | 'service' | 'kitchen' | 'stock'
export type Session = { csrf: string; role: Role; name: string; demo: boolean }
export type Product = { id: string; name: string; description: string; price: string; image: string; category_id: string; available: boolean; active: boolean; recipes?: Recipe[] }
export type Recipe = { ingredient_id: string; quantity: string; unit: string }
export type Menu = { products: Product[]; categories: {id:string;name:string}[]; tables:{id:string;number:number}[]; updated_at:string }
export type CartItem = {product_id:string; name:string; price:string; quantity:number; notes:string}
export type Order = {id:string;number:number;name:string;mode:'table'|'pickup'|'delivery';address:string;table_id:string|null;table_number:number|null;tab_id:string;status:string;payment_status:string;payment_method:string;total:string;version:number;cancel_requested:boolean;created_at:string;external:boolean;items:CartItem[];history:{status:string;actor:string;reason:string;created_at:string}[]}
export type Tab = {id:string;name:string;table_id:string|null;table_number:number|null;total:string;paid:string;balance:string;closed:boolean;orders:Order[];payments:{id:string;amount:string;status:string;method:string;provider:string}[]}
export const statuses:Record<string,string> = {waiting:'Em espera',preparing:'Em preparo',ready:'Pronto',delivering:'Em entrega',delivered:'Entregue',cancelled:'Cancelado'}
export const roles:Record<Role,string> = {client:'Cliente',manager:'Gerente',service:'Atendimento',kitchen:'Cozinha',stock:'Almoxarife'}
export const modes:Record<string,string> = {table:'Na mesa',pickup:'Retirada',delivery:'Entrega'}
export const money = (n:string|number) => new Intl.NumberFormat('pt-BR',{style:'currency',currency:'BRL'}).format(Number(n))
export const time = (n:string) => new Intl.DateTimeFormat('pt-BR',{hour:'2-digit',minute:'2-digit',timeZone:'America/Sao_Paulo'}).format(new Date(n))
