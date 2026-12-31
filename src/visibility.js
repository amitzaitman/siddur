function setupVisibility(){
 const key='siddur-hidden-v1', menu=document.querySelector('dialog'), main=document.querySelector('main');
 const chapters=[...menu.querySelectorAll('.chapter')];
 const byId=id=>document.getElementById(id);
 const eye='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8" aria-hidden="true"><path d="M2 12Q6 4.7 12 4.7T22 12Q18 19.3 12 19.3T2 12Z"/><circle cx="12" cy="12" r="3.1"/><path class="slash" d="M3 3L21 21"/></svg>';
 function button(){
  const b=document.createElement('button');b.type='button';b.className='eye';b.innerHTML=eye;return b
 }
 function describe(b,t,off){
  b.title=(off?'הצגה מחדש של ':'הסתרת ')+t;b.setAttribute('aria-label',b.title);b.setAttribute('aria-pressed',String(off))
 }
 const groups=chapters.map(ch=>{
  const summary=ch.querySelector('summary'),title=summary.textContent;
  const links=[...ch.querySelectorAll('a')],toggle=button();
  const label=document.createElement('span');label.textContent=title;summary.replaceChildren(label,toggle);
  const items=links.map(a=>{
   const id=a.hash.slice(1),row=document.createElement('div'),b=button();
   row.className='prayerRow';a.before(row);row.append(a,b);
   return {id,a,row,b,h:byId(id),get title(){return a.textContent}}
  });
  return {title,items,toggle,ch}
 });
 const items=groups.flatMap(g=>g.items),known=new Set(items.map(x=>x.id));
 let hidden=new Set(),stored=true;
 try{hidden=new Set(JSON.parse(localStorage.getItem(key)||'[]').filter(id=>known.has(id)))}catch{}
 const box=document.createElement('div');box.className='visibilityHelp';
 box.innerHTML='<div>לחיצה על כותרת בתוך התפילה פותחת תפריט להסתרה ולסימנייה. מחזירים תפילה שהוסתרה בעין שלידה בתפריט הסדר.</div><div class="resetRow"><span role="status"></span><button type="button">ביטול כל ההסתרות</button></div>';
 document.querySelector('#shown').append(box);
 const count=box.querySelector('span'),reset=box.querySelector('button');
 const rows=[...main.children],bounds=new Map();
 // Include the introductory instructions with the prayer that follows them.
 const lead=new Set('s-1_5 s-1_17 s3_3 s3_22 s3_28 s4_3 s5_7 s5_12 s5_14 s5_16 s5_18 s5_20 s5_22 s5_24 s5_26 s5_28 s5_33 s5_37 s6_5 s7_6 s7_15 s8_0 s8_20 s9_11 s11_26 s12_17 s13_3 s13_5 s13_17 s13_24 day1 day2 day3 day4 day5 day6 s18_12 s19_5'.split(' '));
 for(const x of items){
  let i=rows.indexOf(x.h);
  if(i<0)continue;
  if(lead.has(x.id))while(i>0&&rows[i-1].matches('small:not([id]),details.explain:not([id])')&&!rows[i-1].querySelector('.prayerBody'))i--;
  bounds.set(i,x)
 }
 let current=null;
 for(const [i,n] of rows.entries()){
  if(n.tagName==='FOOTER')break;
  if(bounds.has(i))current=bounds.get(i);
  if(current)(current.nodes??=[]).push(n)
 }
 const shortcuts=[...document.querySelectorAll('header a[href^="#"],main a[href^="#"]')];
 const refreshSearch=setupPrayerSearch(menu,groups,x=>change([x],false));
 const bookmark=setupBookmark(menu,items);
 function render(){
  for(const x of items){
   const off=hidden.has(x.id);
   for(const n of x.nodes||[])n.classList.toggle('userHidden',off);
   x.row.classList.toggle('muted',off);x.row.hidden=x.h.classList.contains('omitted')&&!off;
   describe(x.b,x.title,off);
   if(off){x.a.setAttribute('aria-label','הצגה מחדש של '+x.title)}
   else{x.a.removeAttribute('aria-label')}
  }
  for(const g of groups){
   const all=g.items.every(x=>hidden.has(x.id)),some=g.items.some(x=>hidden.has(x.id));
   g.ch.classList.toggle('allHidden',all);
   g.ch.hidden=g.items.every(x=>x.row.hidden);
   describe(g.toggle,'המדור '+g.title,all);
   if(some&&!all)g.toggle.setAttribute('aria-pressed','mixed')
  }
  for(const a of shortcuts)a.classList.toggle('userHidden',byId(a.hash.slice(1))?.classList.contains('userHidden')||false);
  count.textContent=(hidden.size?hidden.size===1?'הוסתר קטע אחד':'הוסתרו '+hidden.size+' קטעים':'אין הסתרות אישיות')+(stored?'':' · השמירה זמינה רק עד לרענון');
  reset.hidden=!hidden.size;
  if(location.hash&&byId(location.hash.slice(1))?.classList.contains('userHidden'))history.replaceState(null,'',location.pathname+location.search);
  refreshSearch();bookmark.refresh();
  active()
 }
 function change(list,off){
  settle();
  const anchor=rows.find(n=>n.offsetHeight&&n.getBoundingClientRect().bottom>110&&n.getBoundingClientRect().top<innerHeight);
  const oldY=anchor?.getBoundingClientRect().top,scroll=menu.scrollTop;
  for(const x of list)off?hidden.add(x.id):hidden.delete(x.id);
  try{localStorage.setItem(key,JSON.stringify([...hidden]));stored=true}catch{stored=false}
  render();menu.scrollTop=scroll;
  if(anchor){
   if(anchor.offsetHeight)window.scrollBy(0,anchor.getBoundingClientRect().top-oldY);
   else (rows.slice(rows.indexOf(anchor)).find(n=>n.offsetHeight&&n.tagName!=='FOOTER')||byId('todayBox')).scrollIntoView({block:'start'})
  }
 }
 // The notice reports a change made from a heading and offers to undo it.
 const notice=document.createElement('div');notice.className='notice';notice.hidden=true;
 notice.innerHTML='<span role="status"></span><div><button type="button">ביטול</button><button type="button">הסתרת כל המדור</button></div>';
 document.body.append(notice);
 const said=notice.querySelector('span'),[undo,more]=notice.querySelectorAll('button');
 let timer;
 function dismiss(){clearTimeout(timer);notice.hidden=true}
 function wait(){clearTimeout(timer);timer=setTimeout(()=>notice.matches(':focus-within,:hover')?wait():dismiss(),8000)}
 function announce(text,whole){said.textContent=text;more.hidden=!whole;notice.hidden=false;wait()}
 function hideHere(x,g){
  settle();
  const before=new Set(hidden),y=x.h.getBoundingClientRect().top;
  change([x],true);
  announce('הוסתר: '+x.title,!g.items.every(i=>i===x||i.row.hidden||hidden.has(i.id)));
  more.onclick=()=>{change(g.items,true);announce('הוסתר המדור '+g.title);undo.focus({preventScroll:true})};
  undo.onclick=()=>{
   change(g.items.filter(i=>!before.has(i.id)),false);dismiss();
   scrollBy(0,x.h.getBoundingClientRect().top-y);x.h.firstChild.focus({preventScroll:true})
  }
 }
 function markHere(x){
  const before=bookmark.mark,here=bookmark.isAt(x);
  bookmark.store(here?null:bookmark.start(x));
  announce((here?'הסימנייה נמחקה: ':'הסימנייה נשמרה: ')+x.title+(bookmark.temporary?' · עד לרענון בלבד':''));
  undo.onclick=()=>{bookmark.store(before);dismiss();x.h.firstChild.focus({preventScroll:true})};
  x.h.firstChild.focus({preventScroll:true})
 }
 // Tapping a heading opens a small menu, so that a stray touch changes nothing.
 const tools=document.createElement('div');tools.className='headingMenu';tools.id='headingMenu';
 tools.setAttribute('role','group');
 tools.innerHTML='<button type="button">הסתרת התפילה</button><button type="button"></button>';
 const [hide,keep]=tools.children;
 let opener;
 function closeTools(){
  if(!opener)return;
  tools.remove();opener.setAttribute('aria-expanded','false');opener=null
 }
 function openTools(x,g){
  const again=opener===x.h.firstChild;
  closeTools();
  if(again)return;
  dismiss();settle();
  opener=x.h.firstChild;opener.setAttribute('aria-expanded','true');
  tools.setAttribute('aria-label',x.title);
  keep.textContent=bookmark.isAt(x)?'מחיקת הסימנייה מכאן':bookmark.mark?'העברת הסימנייה לכאן':'שמירת סימנייה כאן';
  hide.onclick=()=>{closeTools();hideHere(x,g)};
  keep.onclick=()=>{closeTools();markHere(x)};
  // Keep the menu next to its heading in the reading order.
  x.h.after(tools);
  const r=opener.getBoundingClientRect(),w=tools.offsetWidth,h=tools.offsetHeight,wide=document.documentElement.clientWidth;
  const left=Math.max(12,Math.min(wide-w-12,x.h.dataset.tier==='part'?r.right-w:r.left+(r.width-w)/2));
  const top=r.bottom+6+h>innerHeight-12&&r.top-h-6>110?r.top-h-6:r.bottom+6;
  const base=tools.offsetParent.getBoundingClientRect();
  tools.style.left=left-base.left+'px';tools.style.top=top-base.top+'px';
  hide.focus({preventScroll:true})
 }
 document.addEventListener('pointerdown',e=>{if(opener&&!tools.contains(e.target)&&!opener.contains(e.target))closeTools()});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&opener){const back=opener;closeTools();back.focus({preventScroll:true})}});
 // Safari does not focus a button on click, so only a real move of the focus closes the menu.
 tools.addEventListener('focusout',e=>{if(e.relatedTarget&&!tools.contains(e.relatedTarget)&&e.relatedTarget!==opener)closeTools()});
 addEventListener('resize',closeTools);
 for(const g of groups)for(const x of g.items){
  const b=document.createElement('button');b.type='button';b.className='headingButton';
  b.setAttribute('aria-expanded','false');b.title='הסתרה וסימנייה';
  b.append(...x.h.childNodes);x.h.append(b);b.onclick=()=>openTools(x,g)
 }
 for(const d of document.querySelectorAll('dialog'))d.addEventListener('toggle',()=>{dismiss();closeTools()});
 reset.onclick=()=>change(items,false);
 for(const g of groups){
  g.toggle.onclick=e=>{e.preventDefault();e.stopPropagation();change(g.items,!g.items.every(x=>hidden.has(x.id)))};
  for(const x of g.items){
   x.b.onclick=()=>change([x],!hidden.has(x.id));
   x.a.addEventListener('click',e=>{if(hidden.has(x.id)){e.preventDefault();e.stopImmediatePropagation();change([x],false)}},true);
  }
 }
 document.addEventListener('calendar-applied',()=>{closeTools();render()});
 render()
}

function setupPrayerSearch(menu,groups,restore){
 const panel=document.createElement('div');
 panel.className='prayerSearch';
 panel.innerHTML=`<div class="searchBar">
  <input type="search" aria-label="חיפוש תפילה או מדור" placeholder="חיפוש תפילה או מדור" autocomplete="off" enterkeyhint="search">
  <button type="button" hidden>ניקוי</button>
 </div><div role="status"></div><div class="searchResults"></div>`;
 menu.querySelector('nav').after(panel);
 const input=panel.querySelector('input'),clear=panel.querySelector('button');
 const status=panel.querySelector('[role=status]'),results=panel.querySelector('.searchResults');
 const normalize=s=>s.normalize('NFD').replace(/[\u0591-\u05bd\u05bf\u05c1\u05c2\u05c4\u05c5\u05c7'״׳"]/g,'')
  .replace(/[\s·־–-]+/g,' ').trim();
 const entries=groups.flatMap(g=>g.items.map(item=>({
  item,section:g.title,group:normalize(g.title)
 })));
 function refresh(){
  const q=normalize(input.value);
  clear.hidden=!input.value;
  menu.classList.toggle('searching',!!q);
  results.replaceChildren();
  status.textContent='';
  if(!q)return;
  // Keep liturgical order within each rank, and respect the calendar filter.
  const matches=[];
  for(const entry of entries){
   const {item,group}=entry,title=normalize(item.title);
   if(item.h.classList.contains('omitted'))continue;
   const rank=title===q?0:title.endsWith(" "+q)?1:title.includes(q)?2:group.includes(q)?3:-1;
   if(rank>=0)matches.push({...entry,rank});
  }
  matches.sort((a,b)=>a.rank-b.rank);
  status.textContent=matches.length?'תוצאות בתצוגה הנוכחית · '+matches.length:'אין התאמות בתצוגה הנוכחית. אפשר לנסות שם קצר יותר.';
  for(const {item,section} of matches){
   const off=item.row.classList.contains('muted');
   const result=document.createElement(off?'button':'a');
   if(off){
    result.type='button';
    result.onclick=()=>{restore(item);input.focus()};
   }else{
    result.href=item.a.hash;
    result.onclick=()=>menu.close();
   }
   result.textContent=item.title;
   const detail=document.createElement('span');
   detail.textContent=section+(off?' · לחיצה להצגה מחדש':'');
   result.append(detail);
   results.append(result);
  }
 }
 function reset(){input.value='';refresh();menu.scrollTop=0}
 input.oninput=()=>{refresh();menu.scrollTop=0};
 clear.onclick=()=>{reset();input.focus()};
 input.onkeydown=e=>{
  if(e.isComposing)return;
  if(e.key==='Escape'&&input.value){e.preventDefault();reset()}
  if(e.key==='Enter'){
   e.preventDefault();
   const first=results.firstElementChild;
   if(first?.matches('a')&&results.childElementCount===1)first.click();
   else first?.focus();
  }
 };
 menu.addEventListener('close',()=>{if(input.value)reset()});
 return refresh
}
