'use strict';
(() => {
  // The bearer key stays in the URL fragment. Never persist it in storage or send it with requests.
  const keyText = location.hash.slice(1).split('.')[0];
  const page = new URLSearchParams(location.search).get('s') || 'index';
  const notice = document.getElementById('message');
  if (!/^[\w-]{43}$/.test(keyText) || !/^[a-z0-9]{1,14}$/.test(page)) return;
  if (!window.crypto?.subtle || !window.DecompressionStream) {
    notice.textContent = 'Для просмотра откройте ссылку в актуальной версии Safari, Chrome или Firefox.';
    return;
  }

  const anchor = (hash = location.hash) => hash.includes('.') ? '#' + hash.split('.')[1] : '';
  const fragment = mark => '#' + keyText + (mark ? '.' + mark.slice(1) : '');
  function route(target) {
    const [file, mark] = target.split('#');
    if (!file) return fragment('#' + mark);
    if (!/^[a-z0-9]+\.html$/.test(file)) return target;
    const dest = file === 'index.html' ? './' : '?s=' + file.slice(0, -5);
    return dest + fragment(mark ? '#' + mark : '');
  }
  function scrollToAnchor() {
    if (location.hash.slice(1).split('.')[0] !== keyText) return location.reload();
    const id = anchor().slice(1);
    if (id && !/^p\d+$/.test(id)) {
      const node = document.getElementById(id);
      if (id === 'main') {
        node.tabIndex = -1;
        node.focus({preventScroll:true});
      }
      node?.scrollIntoView();
    }
  }

  async function load() {
    const bytes = Uint8Array.from(atob(keyText.replace(/-/g,'+').replace(/_/g,'/') + '='), ch => ch.charCodeAt(0));
    const key = await crypto.subtle.importKey('raw', bytes, 'AES-GCM', false, ['decrypt']);
    async function read(id) {
      const res = await fetch('data/' + id + '.bin', {credentials:'omit', referrerPolicy:'no-referrer'});
      if (!res.ok) throw new Error('Unavailable');
      const buf = new Uint8Array(await res.arrayBuffer());
      const compressed = await crypto.subtle.decrypt({
        name: 'AES-GCM', iv:buf.subarray(0,12), additionalData:new TextEncoder().encode(id)
      }, key, buf.subarray(12));
      const stream = new Blob([compressed]).stream().pipeThrough(new DecompressionStream('gzip'));
      return new Response(stream).json();
    }
    const {title, content, scheme} = await read(page);
    if (location.hash.slice(1).split('.')[0] !== keyText) return location.reload();
    document.title = title;
    if (scheme) document.body.dataset.scheme = scheme;
    document.body.innerHTML = content;
    for (const link of document.querySelectorAll('a[href]')) {
      const target = link.getAttribute('href');
      if (target.startsWith('#') || /^[a-z0-9]+\.html/.test(target)) link.setAttribute('href', route(target));
    }
    catalog();
    if (page === 'reference') appendix();
    window.addEventListener('hashchange', scrollToAnchor);
    scrollToAnchor();

    // Load the small drawing previews in batches, including cloned search results.
    if (page !== 'index') return;
    const batches = new Map();
    const observer = new IntersectionObserver(items => {
      for (const {target, isIntersecting} of items) {
        if (!isIntersecting) continue;
        observer.unobserve(target);
        const {batch, thumb} = target.dataset;
        if (!batches.has(batch)) batches.set(batch, read(batch));
        batches.get(batch).then(list => {
          target.src = list[thumb];
        }).catch(() => {
          batches.delete(batch);
          target.alt = 'Открыть схему';
          target.style.visibility = 'visible';
        });
      }
    }, {rootMargin:'420px'});
    const watch = root => root.querySelectorAll('img[data-thumb]:not([src])').forEach(img => observer.observe(img));
    watch(document);
    const results = document.getElementById('found');
    new MutationObserver(() => watch(results)).observe(results, {childList:true});
  }
  notice.textContent = 'Открываем страницу…';
  load().catch(error => {
    notice.textContent = error.name === 'OperationError'
        ? 'Ссылка недействительна. Убедитесь, что она скопирована полностью.'
        : 'Не удалось открыть страницу. Проверьте соединение и обновите её.';
  });

  function catalog() {
    'use strict';
const one=(s,el=document)=>el.querySelector(s);
const all=(s,el=document)=>Array.from(el.querySelectorAll(s));
const input=one('input[type=search]');
const norm=s=>s.toLowerCase().replace(/ё/g,'е').replace(/[авсекму]/g,c=>({'а':'a','в':'b','с':'c','е':'e','к':'k','м':'m','у':'y'})[c]).replace(/[^a-zа-я0-9]/g,'');
const terms=()=>input.value.trim().split(/\s+/).map(norm).filter(Boolean);
const match=(keys,str)=>keys.every(word=>norm(str).includes(word));
const toast=one('.toast');
let dismiss;
function status(message){
 clearTimeout(dismiss);
 toast.textContent=message;
 dismiss=setTimeout(()=>toast.textContent='',2100);
}
async function copy(b){
 const value=b.dataset.copy;
 const select=()=>{
  const text=one('code',b.parentNode);
  const range=document.createRange();
  range.selectNodeContents(text);
  const sel=window.getSelection();
  sel.removeAllRanges();sel.addRange(range);
 };
 try { await navigator.clipboard.writeText(value); }
 catch(err) {
  select();
  let ok=false;
  try {ok=document.execCommand('copy');}catch(e){}
  if(!ok){status('Артикул выделен. Выберите «Копировать».');return;}
  window.getSelection().removeAllRanges();
 }
 status('Скопировано '+value);
}
if(one('.directory')){
 const data=JSON.parse(one('#data').textContent);
 const model=one('#model'),found=one('#found');
 const families=all('.family'),tiles=all('.tile'),groups=all('.directory nav a');
 const text=(tag,txt,cls='')=>{
  const el=document.createElement(tag);el.className=cls;el.textContent=txt;return el;
 };
 const clear=()=>{input.value='';filter();input.focus()};
 function filter(){
  const q=terms();
  const version=model.value;
  for(const a of tiles)a.hidden=!!version&&!a.dataset.model.includes(version);
  for(const f of families)f.hidden=q.length>0||!one('.tile:not([hidden])',f);
  for(const a of groups)a.hidden=!one('.tile:not([hidden])',one(anchor(a.hash)));
  found.replaceChildren();
  found.hidden=!q.length;
  if(!q.length)return;
  // A code or section title opens the drawing without listing every fastener first.
  const byCode=tiles.filter(t=>!t.hidden && q.length===1 && norm(t.dataset.code)===q[0]);
  const byName=byCode.length?byCode:tiles.filter(t=>!t.hidden && match(q,t.dataset.code+' '+one('h3',t).textContent));
  if(byName.length){
    const cards=text('div','','cards');
    for(const t of byName)cards.append(t.cloneNode(true));
    found.append(text('h2','Схемы · '+byName.length),cards);
    if(byCode.length)return;
    cards.style.marginBottom='28px';
  }

  const rows=data.filter(([c,p,part,name,usage,title])=>
   usage.includes(version)&&match(q,[c,part,name,usage,title].join(' ')));
  const area=text('div','','results');
  found.append(text('h2','Результаты поиска · '+rows.length),area);
  if(!rows.length)area.append(text('p','Проверьте артикул или выберите другую модификацию.','empty'));
  for(const [code,p,part,name,usage,title] of rows){
   const a=text('a','','find-link');a.href=route(code.toLowerCase()+'.html#p'+p);
   const body=text('span','');
   body.append(text('strong',name),text('small',title+' · поз. '+p+' · '+usage));
   a.append(text('span',code,'code'),body,text('code',part));area.append(a);
  }
  const b=text('button','Сбросить поиск','clear');b.onclick=clear;found.append(b);
 }
 function markGroup(){
   for(const a of groups)a.classList.toggle('chosen',anchor()===anchor(a.hash));
 }
 for(const a of groups)a.addEventListener('click',()=>{input.value='';filter()});
 window.addEventListener('hashchange',markGroup);markGroup();
 input.addEventListener('input',filter);
 model.addEventListener('change',filter);
 window.addEventListener('pageshow',filter);
 filter();
}else if(one('.workspace')){
 const jump=one('#jump'),workspace=one('.workspace'),dialog=one('dialog');
 const papers=all('.info'),rows=all('tbody tr');
 const chart=one('.diagram');
 const canvas=one('.canvas'),zoomed=one('.zoomed');
 const panelByPos=new Map(papers.map(el=>[el.dataset.panel,el]));
 const list=Array.from(panelByPos.keys());
 const numbers=one('.picker');
 const blank=one('.empty');
 let current='',zoom=0;
 jump.onchange=()=>{const dest=jump.value;jump.value=page+'.html';location.href=route(dest)};
 const imageCopy=chart.cloneNode(true);
 zoomed.append(imageCopy);
 const pins=all('.pin'), result=one('.modal-result');
 function choose(pos,save=false){
  if(!panelByPos.has(pos))pos=workspace.dataset.default;
  current=pos;
  const active=panelByPos.get(pos);
  papers.forEach(el=>{el.hidden=el!==active});
  for(const pin of pins)pin.setAttribute('aria-pressed',String(pin.dataset.pos===pos));
  for(const r of rows)r.classList.toggle('active',r.dataset.row===pos);
  one('.badge',numbers).textContent=pos;
  one('#position').value=pos;
  for(const g of all('.group-line[data-parent]'))g.classList.toggle('selected',g.dataset.parent===pos);
  result.textContent='№ '+pos+' · '+one('h2',active).textContent+' → К артикулам';
  one('.numbers',active).scrollTop=0;
  if(save&&anchor()!=='#p'+pos){
   try{history.replaceState(null,'',fragment('#p'+pos))}catch(e){location.hash=fragment('#p'+pos)}
  }
 }
 function update(){
  const h=anchor().match(/^#p(\d+)$/);
  if(h||!current)choose(h?h[1]:workspace.dataset.default);
 }
 one('#position').onchange=e=>choose(e.target.value,true);
 update();window.addEventListener('hashchange',update);
 function tableFilter(){
  const q=terms();
  for(const r of rows){
   const text=one('.nm',r).textContent+' '+one('code',r).textContent;
   r.hidden=!(q.length===1&&q[0]===r.dataset.row)&&!match(q,text);
  }
  blank.hidden=rows.some(r=>!r.hidden);
 }
 input.addEventListener('input',tableFilter);
 window.addEventListener('pageshow',tableFilter);
 one('.clear').onclick=()=>{input.value='';tableFilter();input.focus()};
 document.addEventListener('click',e=>{
  const target=e.target;
  const b=target.closest('.copy');
  if(b){copy(b);return;}
  const row=target.closest('[data-row]'),pin=target.closest('.pin'),step=target.closest('.step');
  if(row){
   if(window.getSelection().toString()&&!target.closest('button'))return;
   choose(row.dataset.row,true);
   workspace.scrollIntoView({block:'start'});
  }else if(pin){
   choose(pin.dataset.pos,true);
   if(!dialog.open&&innerWidth<=880&&one('.partbox').getBoundingClientRect().top>innerHeight-185){
    workspace.scrollIntoView({block:'start'});
   }
  }else if(step){
   choose(list[(list.indexOf(current)+Number(step.dataset.move)+list.length)%list.length],true);
  }
 });
 for (const mark of all('.pin[data-assembly],.xref')) {
  const updateHover=on => {
   const key=mark.dataset.pos||mark.textContent;
   for (const g of all('.group-line[data-parent]',mark.closest('.diagram')))
    if(g.dataset.parent===key)g.classList.toggle('active',on);
  };
  mark.addEventListener('pointerenter',()=>updateHover(true));
  mark.addEventListener('pointerleave',()=>updateHover(false));
 }
 const scales=[1,1.4,2,2.8,4,5.6];
 function scale(reset=false){
  const before=zoomed.offsetWidth;
  const centerX=before ? (canvas.scrollLeft+canvas.clientWidth/2)/before : .5;
  const centerY=before ? (canvas.scrollTop+canvas.clientHeight/2)/before : .5;
  const ratio=one('img',chart).naturalWidth/one('img',chart).naturalHeight;
  const fit=Math.min(canvas.clientWidth-4,(canvas.clientHeight-32)*ratio);
  zoomed.style.width=Math.round(fit*scales[zoom])+'px';
  canvas.scrollLeft=reset?0:centerX*zoomed.offsetWidth-canvas.clientWidth/2;
  canvas.scrollTop=reset?0:centerY*zoomed.offsetWidth-canvas.clientHeight/2;
  for(const button of all('[data-zoom]'))button.disabled=zoom+Number(button.dataset.zoom)<0||zoom+Number(button.dataset.zoom)>=scales.length;
 }
 one('#expand').onclick=()=>{
  dialog.showModal();
  zoom=canvas.clientWidth<700?3:0;
  scale(true);
  if(zoom>0){const pin=one('[aria-pressed=true]',zoomed);pin.scrollIntoView({block:'center',inline:'center'})}
 };
 // The image itself is a second way to open the existing zoom control.
 one('img',chart).addEventListener('click',e=>{
  const bounds=e.target.getBoundingClientRect();
  const x=(e.clientX-bounds.left)/bounds.width;
  const y=(e.clientY-bounds.top)/bounds.height;
  one('#expand').click();
  const enlarged=one('img',zoomed).getBoundingClientRect();
  const box=canvas.getBoundingClientRect();
  canvas.scrollLeft+=enlarged.left+x*enlarged.width-box.left-box.width/2;
  canvas.scrollTop+=enlarged.top+y*enlarged.height-box.top-box.height/2;
 });
 for(const button of all('[data-zoom]'))button.onclick=()=>{zoom+=Number(button.dataset.zoom);scale()};
 window.addEventListener('resize',()=>{if(dialog.open)scale()});
 one('#close').onclick=()=>dialog.close();
 result.onclick=()=>{dialog.close();one('.partbox').scrollIntoView({block:'nearest'})};
 dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
}

// Links in the original diagram and its enlarged copy use the same accessible name.
{
  const links = all('a.xref');
  if (links.length) {
    const tip = document.createElement('div');
    tip.className = 'scheme-tooltip';
    tip.setAttribute('role','tooltip');
    tip.hidden = true;
    let active;
    function hide() {
      active = null;
      tip.hidden = true;
    }
    function position() {
      if (!active) return;
      const r = active.getBoundingClientRect();
      const bounds = active.closest('.canvas')?.getBoundingClientRect();
      if (r.bottom < (bounds?.top ?? 0) || r.top > (bounds?.bottom ?? innerHeight) ||
          r.right < (bounds?.left ?? 0) || r.left > (bounds?.right ?? innerWidth)) return hide();
      const center = r.left + r.width / 2;
      const width = tip.offsetWidth, height = tip.offsetHeight;
      const left = Math.max(12, Math.min(center - width / 2, innerWidth - width - 12));
      const below = r.top < height + 18;
      tip.classList.toggle('below',below);
      tip.style.left = left + 'px';
      tip.style.top = (below ? r.bottom + 10 : r.top - height - 10) + 'px';
      tip.style.setProperty('--tip-x',Math.max(14,Math.min(width - 14,center - left))+'px');
    }
    function show(link) {
      active = link;
      // The dialog occupies the top layer. Keep the tooltip outside its scrolling canvas.
      const owner = link.closest('dialog') || document.body;
      if (tip.parentNode !== owner) owner.append(tip);
      tip.textContent = link.dataset.name;
      tip.hidden = false;
      position();
    }
    for (const link of links) {
      link.addEventListener('pointerenter', e => { if (e.pointerType !== 'touch') show(link) });
      link.addEventListener('pointerleave', () => { if (active === link) hide() });
      link.addEventListener('focus', () => { if (link.matches(':focus-visible')) show(link) });
      link.addEventListener('blur', () => { if (active === link) hide() });
      link.addEventListener('click',hide);
    }
    document.addEventListener('keydown', e => {
      if (e.key === 'Escape' && active) {
        e.preventDefault();
        hide();
      }
    });
    document.addEventListener('scroll',position,true);
    window.addEventListener('resize',position);
    window.addEventListener('pagehide',hide);
    one('dialog').addEventListener('close',hide);
    one('.related select').addEventListener('change', e => {
      const target = e.target.value;
      e.target.selectedIndex = 0;
      if (target) location.assign(route(target));
    });
  }
}

  }
  function appendix() {
    (() => {
  'use strict';
  const ap = document.getElementById('ap');
  const get = id => document.getElementById('ap-' + id);
  const articles = [...ap.querySelectorAll('article[data-page]')];
  const links = [...get('nav').querySelectorAll('a')];
  const query = get('query'), select = get('select'), viewport = ap.querySelector('.ap-viewport');
  const reader = ap.querySelector('.ap-reader'), modal = get('modal'), full = get('full');
  const baseTitle = document.title;
  let index = 0, zoom = 100, pending = null, drag;
  function show(scroll) {
    if (anchor() === '#main') return;
    index = Math.max(0,articles.findIndex(a => '#' + a.dataset.page === anchor()));
    const active = articles[index], {page,ref,name} = active.dataset;
    articles.forEach((a,i) => {
      a.hidden = i !== index;
      if (i===index) links[i].setAttribute('aria-current','page');
      else links[i].removeAttribute('aria-current');
    });
    const menu=get('nav'), link=links[index];
    if(menu.clientHeight) {
      const offset=link.getBoundingClientRect().top-menu.getBoundingClientRect().top;
      if(offset<0 || offset+link.offsetHeight>menu.clientHeight)
        menu.scrollTop+=offset-menu.clientHeight/2;
    }
    select.value = page;


    document.title = ref + ' · ' + name + ' · ' + baseTitle;
    get('status').textContent = (index+1) + ' из ' + articles.length;
    for(const [delta,button,anchor,arrow] of [[-1,'prev','prior','← '],[1,'next','after',' →']]) {
      const dest=articles[index+delta];
      get(button).disabled=!dest;
      const a=get(anchor);
      a.style.visibility=dest?'visible':'hidden';
      if(dest){
        a.href=fragment('#'+dest.dataset.page);
        a.textContent=delta<0 ? arrow + dest.dataset.ref : dest.dataset.ref + arrow;
      }
    }
    ap.querySelector('.ap-hit')?.classList.remove('ap-hit');
    if (pending && active.contains(pending)) {
      pending.closest('details').open=true;
      pending.classList.add('ap-hit');
      pending.scrollIntoView({block:'center'});
    } else if (scroll) reader.scrollIntoView({block:'start'});
    pending=null;
  }
  function go(page) {
    const hash = '#' + page;
    if(hash===anchor()) show(true);
    else location.hash=fragment(hash);
  }
  window.addEventListener('hashchange',()=>show(true));
  select.onchange=()=>go(select.value);
  get('prev').onclick=()=>go(articles[index-1].dataset.page);
  get('next').onclick=()=>go(articles[index+1].dataset.page);
  const normalize=s=>s.toLowerCase().replace(/ё/g,'е').replace(/а/g,'a').replace(/в/g,'b').replace(/х/g,'x').replace(/м/g,'m').replace(/[^a-zа-я0-9]/g,'');
  const entries = articles.flatMap(a => {
    const {name,ref,page,group}=a.dataset;
    const items=[...a.querySelectorAll('.ap-list li')];
    return [null,...items].map(row=>({
      key:normalize([ref,group,name,row?.textContent || ''].join(' ')),name,ref,page,row
    }));
  });
  function filter() {
    const keys=query.value.split(/\s+/).map(normalize).filter(Boolean);
    const matches=get('matches');
    matches.replaceChildren();
    get('result').hidden=!keys.length;
    get('nav').hidden=!!keys.length;
    if(!keys.length) return;
    const found = entries.filter(e=>keys.every(k=>e.key.includes(k)));
    const fullPages=new Set(found.filter(e=>!e.row).map(e=>e.page));
    for (const {row,ref,name,page} of found) {
      if(row && fullPages.has(page)) continue;
      const a=document.createElement('a'), badge=document.createElement('b'), span=document.createElement('span');
      a.href=fragment('#'+page);
      badge.textContent=ref;
      span.textContent=row ? row.querySelector('code').textContent : name;
      if(row){
        const label=document.createElement('small');
        label.textContent=row.querySelector('span').textContent;
        span.append(label);
      }
      a.append(badge,span);
      a.onclick=event=>{
        if(event.ctrlKey||event.metaKey||event.shiftKey||event.altKey) return;
        event.preventDefault();
        pending=row;
        query.value='';
        filter();
        go(page);
      };
      matches.append(a);
    }
    get('count').textContent=matches.childElementCount?'Найдено · '+matches.childElementCount:'Совпадений нет. Проверьте номер или название.';
    get('result').scrollTop=0;
  }
  query.oninput=filter;
  query.onkeydown=e=>{
    if(e.key==='Enter') get('matches').querySelector('a')?.click();
    if(e.key==='Escape'){query.value='';filter();}
  };
  const labels=[...ap.querySelectorAll('.ap-links a')];
  ap.querySelectorAll('.ap-pin').forEach((pin,i)=>{
    const label=labels[i];
    for(const [from,to] of [[pin,label],[label,pin]]){
      from.onmouseenter=from.onfocus=()=>to.classList.add('ap-hot');
      from.onmouseleave=from.onblur=()=>to.classList.remove('ap-hot');
    }
  });
  function scale(value) {
    const x=(viewport.scrollLeft+viewport.clientWidth/2)/zoom;
    const y=(viewport.scrollTop+viewport.clientHeight/2)/zoom;
    zoom=Math.min(500,Math.max(100,value));
    full.style.width=zoom+'%';
    get('fit').textContent=zoom+'%';
    get('in').disabled=zoom>=500;
    get('out').disabled=zoom<=100;
    viewport.scrollLeft=x*zoom-viewport.clientWidth/2;
    viewport.scrollTop=y*zoom-viewport.clientHeight/2;
  }
  function expand() {
    const article=articles[index],img=article.querySelector('img');
    full.src=img.src;
    full.alt=img.alt;
    get('caption').textContent=article.dataset.ref+' · '+article.dataset.name;
    modal.showModal();
    scale(window.innerWidth<700 ? 200 : 100);
    viewport.scrollTo(0,0);
  }
  get('zoom').onclick=expand;
  ap.querySelectorAll('.ap-expand').forEach(b=>b.onclick=expand);
  get('close').onclick=()=>modal.close();
  get('in').onclick=()=>scale(zoom+50);
  get('out').onclick=()=>scale(zoom-50);
  get('fit').onclick=()=>scale(100);
  full.ondragstart=()=>false;
  full.onpointerdown=e=>{
    if(e.pointerType!=='mouse'||e.button!==0) return;
    full.setPointerCapture(e.pointerId);
    drag=[e.clientX+viewport.scrollLeft,e.clientY+viewport.scrollTop];
  };
  full.onlostpointercapture=()=>{drag=null};
  full.onpointermove=e=>{if(drag) viewport.scrollTo(drag[0]-e.clientX,drag[1]-e.clientY)};
  document.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.altKey||e.metaKey||e.target.matches('input,select,textarea')) return;
    if(modal.open) {
      if(e.key==='+'||e.key==='=') scale(zoom+50);
      if(e.key==='-') scale(zoom-50);
      if(e.key==='0') scale(100);
    } else if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
      e.preventDefault();
      get(e.key==='ArrowLeft'?'prev':'next').click();
    }
  });
  show(false);
  filter();
})();

  }
})();
