"""Deterministic original SVG illustrations and install icons; no remote media."""
from pathlib import Path
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]/'frontend/public'
images = root/'images'
images.mkdir(parents=True,exist_ok=True)
base = '<svg xmlns="http://www.w3.org/2000/svg" width="500" height="380" viewBox="0 0 500 380"><defs><linearGradient id="bun" x2="0" y2="1"><stop stop-color="#e9b666"/><stop offset="1" stop-color="#bb632b"/></linearGradient><linearGradient id="patty" x2="0" y2="1"><stop stop-color="#653e24"/><stop offset="1" stop-color="#38251c"/></linearGradient><filter id="shadow"><feGaussianBlur stdDeviation="7"/></filter></defs><ellipse cx="250" cy="330" rx="155" ry="14" fill="#5d4029" opacity=".16" filter="url(#shadow)"/>'
end = '</svg>'
for name in ['burger','double','green']:
    extra = '<path d="M110 243Q240 260 390 240L380 258Q250 280 120 258Z" fill="url(#patty)"/>' if name=='double' else ''
    lettuce = '<path d="M95 208Q115 192 140 210Q163 195 182 208Q210 190 230 209Q250 188 275 208Q300 194 325 211Q350 191 395 209L387 226Q362 237 342 222Q310 238 290 221Q260 238 237 221Q210 239 185 221Q159 235 138 218Q115 231 95 217Z" fill="#609240"/>'
    art = '<path d="M104 265Q250 244 394 268L387 292Q250 333 113 292Z" fill="url(#bun)"/><path d="M111 272Q250 300 389 270" stroke="#f5ce82" stroke-width="6" fill="none"/>'+extra+'<path d="M105 224Q250 206 394 227L388 255Q240 276 110 252Z" fill="url(#patty)"/><path d="M112 221L160 231L206 218L249 239L305 225L352 237L394 217L385 205L120 205Z" fill="#efb52d"/>'+lettuce+'<path d="M103 193Q250 176 399 194L389 205Q250 222 113 202Z" fill="#c6472e"/><path d="M104 185C111 77 377 65 399 185Q253 219 104 185Z" fill="url(#bun)"/><path d="M117 171C147 103 349 87 382 172" stroke="#f2cc85" stroke-width="6" fill="none" opacity=".6"/>'
    seeds = ''.join(f'<ellipse cx="{x}" cy="{y}" rx="5" ry="2" fill="#f7dda8" transform="rotate({a} {x} {y})"/>' for x,y,a in [(147,154,-30),(175,132,20),(220,119,-25),(265,113,30),(315,130,-20),(352,151,30),(202,161,20),(254,149,-25),(302,163,30),(231,182,20),(331,185,-25)])
    images.joinpath(name+'.svg').write_text(base+art+seeds+end,encoding='utf-8')
fries = '<ellipse cx="250" cy="269" rx="175" ry="51" fill="#e6ddc8"/><ellipse cx="250" cy="263" rx="163" ry="44" fill="#f6f1e5"/>'
for n in range(20):
    x=127+(n*37)%220;y=127+(n*23)%86;a=-40+(n*17)%80
    fries+=f'<rect x="{x}" y="{y}" width="24" height="130" rx="7" fill="{["#e6aa43","#dc922f","#f0bf60"][n%3]}" stroke="#ca8128" stroke-width="2" transform="rotate({a} {x+12} {y+65})"/>'
fries+='<ellipse cx="366" cy="274" rx="40" ry="23" fill="#e5e1d6"/><ellipse cx="366" cy="268" rx="32" ry="17" fill="#c76d35"/>'
images.joinpath('fries.svg').write_text(base+fries+end)
soda='<rect x="177" y="77" width="143" height="229" rx="24" fill="#ba4e27"/><path d="M177 140Q250 125 320 158V245Q243 225 177 247Z" fill="#f3dcac"/><text x="250" y="196" text-anchor="middle" fill="#963b1c" font-family="sans-serif" font-weight="bold" font-size="32">SODA</text><text x="250" y="221" text-anchor="middle" fill="#963b1c" font-family="sans-serif" font-size="10" letter-spacing="3">BEM GELADA</text><ellipse cx="248" cy="79" rx="67" ry="13" fill="#cac9bc"/><ellipse cx="248" cy="77" rx="58" ry="8" fill="#e5e4d8"/><rect x="241" y="70" width="27" height="12" rx="5" fill="#979e90"/><path d="M191 110V135M191 256V286" stroke="#f2b18b" stroke-width="7" stroke-linecap="round"/>'
images.joinpath('soda.svg').write_text(base+soda+end)
juice='<path d="M192 72L208 306Q250 323 293 306L310 72Z" fill="#e9eadf" opacity=".7"/><path d="M198 120L213 299Q250 313 286 299L302 120Z" fill="#edaa38"/><ellipse cx="250" cy="120" rx="52" ry="14" fill="#f7c35b"/><path d="M224 74L246 266" stroke="#e8dfc5" stroke-width="9"/><circle cx="308" cy="96" r="48" fill="#dc9831"/><circle cx="308" cy="96" r="41" fill="#f4d27b"/><circle cx="308" cy="96" r="35" fill="#f1b34c"/><path d="M308 61V131M273 96H343M282 70L334 123M282 122L334 70" stroke="#f5d281" stroke-width="3"/><ellipse cx="250" cy="302" rx="38" ry="9" fill="#d98c26"/><path d="M206 143L215 282" stroke="#fff8d0" stroke-width="5" opacity=".6"/>'
images.joinpath('juice.svg').write_text(base+juice+end)
brownie='<ellipse cx="250" cy="284" rx="170" ry="46" fill="#eee8da"/><ellipse cx="250" cy="276" rx="156" ry="37" fill="#faf6eb"/><path d="M129 163L262 122L377 174L250 219Z" fill="#5b3021"/><path d="M129 163V247L250 298V219Z" fill="#44271e"/><path d="M250 219L377 174V252L250 298Z" fill="#623829"/>'
for n in range(32):
    x=147+(n*37)%190;y=160+(n*19)%85
    brownie+=f'<circle cx="{x}" cy="{y}" r="{2+n%3}" fill="#9f6c42" opacity=".75"/>'
brownie+='<path d="M154 168L248 199L348 169" stroke="#ccae8a" stroke-width="2" fill="none" stroke-dasharray="4 12"/>'
images.joinpath('brownie.svg').write_text(base+brownie+end)
root.joinpath('logo.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><rect width="100" height="100" rx="25" fill="#ba4e27"/><path d="M30 25V45Q30 55 42 55V76M42 25V45M54 25V45Q54 55 42 55M72 25V76M72 25Q59 42 72 50" fill="none" stroke="#fff8e9" stroke-width="6" stroke-linecap="round"/></svg>')
for size, filename in [(192,'icon-192.png'),(512,'icon-512.png'),(512,'icon-maskable.png')]:
    im=Image.new('RGB',(size,size),'#ba4e27');d=ImageDraw.Draw(im);s=size/100
    def line(points):d.line([(int(x*s),int(y*s)) for x,y in points],fill='#fff8e9',width=int(5*s))
    line([(31,28),(31,46),(41,53),(51,46),(51,28)]);line([(41,28),(41,74)]);line([(68,28),(60,44),(68,49),(68,74)])
    im.save(root/filename)
print('Original illustrations and PWA icons generated.')
