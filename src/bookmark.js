// Store a position within a prayer, independent of the date, font and screen size.
function setupBookmark(menu,items){
 const key='siddur-bookmark-v1',selector='.l,h2,h3';
 const panel=document.createElement('div');
 panel.className='bookmark';
 panel.innerHTML=`
  <button class="resume"><bdi></bdi><span></span></button>
  <div role="status"></div>
  <div class="markActions">
   <button class="saveMark"><svg aria-hidden="true" width="16" height="19" viewBox="0 0 16 19" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M2 2H14V17L8 13L2 17Z"/></svg><span></span></button>
   <button class="clearMark">מחיקת סימנייה</button>
  </div>`;
 menu.querySelector('.prayerSearch').after(panel);
 const [resume,save,clear]=panel.querySelectorAll('button'),status=panel.querySelector('[role=status]');
 let mark=null,temporary=false;
 try{
  const data=JSON.parse(localStorage.getItem(key));
  if(items.some(x=>x.id===data?.id)&&Number.isInteger(data.block)&&Number.isInteger(data.row))mark=data
 }catch{}
 function current(){
  const edge=Math.max(bar.querySelector('nav').getBoundingClientRect().bottom,strip.getBoundingClientRect().bottom);
  const line=lineAt(edge+12,selector);
  if(!line||line.getBoundingClientRect().top>=innerHeight)return;
  let block=line;
  while(block.parentElement!==book)block=block.parentElement;
  const item=items.find(x=>x.nodes?.includes(block));
  if(!item)return;
  return {id:item.id,block:item.nodes.indexOf(block),row:block===line?-1:[...block.querySelectorAll(selector)].indexOf(line),
   text:line.textContent.trim(),portion:block===weekly?portion.value:null}
 }
 function destination(item){
  const block=item.nodes?.[mark.block];
  if(!block||!item.h.offsetHeight||block.closest('.omitted,.userHidden'))return;
  if(block===weekly&&mark.portion!==portion.value)return;
  const line=mark.row===-1?block:block.querySelectorAll(selector)[mark.row];
  if(!line||line.textContent.trim()!==mark.text||line.closest('.omitted,.userHidden'))return;
  const target=layoutLine(line);
  if(target?.offsetHeight)return target
 }
 function refresh(message=''){
  if(!menu.open)return;
  const here=current(),item=items.find(x=>x.id===mark?.id);
  resume.hidden=clear.hidden=!item;
  save.hidden=!here;
  panel.hidden=!here&&!item&&!message;
  save.querySelector('span').textContent=item?'העברת הסימנייה לכאן':'שמירת סימנייה כאן';
  if(item){
   const target=destination(item);
   resume.disabled=!target;
   resume.querySelector('bdi').textContent=(target?'חזרה לסימנייה · ':'סימנייה · ')+item.title;
   resume.querySelector('span').textContent=target?(target===item.h?'':target.textContent.trim()):
    item.h.classList.contains('userHidden')?'הקטע מוסתר. אפשר להחזיר אותו בעין שליד שמו.':'הקטע אינו זמין בתצוגה הנוכחית';
   save.disabled=!!here&&here.id===mark.id&&here.block===mark.block&&here.row===mark.row&&!!target;
   if(save.disabled)save.querySelector('span').textContent='הסימנייה כאן'
  }else save.disabled=false;
  status.textContent=temporary?'השינוי יישמר עד לרענון בלבד':message
 }
 function update(next){
  mark=next;
  try{
   if(mark)localStorage.setItem(key,JSON.stringify(mark));else localStorage.removeItem(key);
   temporary=false
  }catch{temporary=true}
  refresh(mark?'הסימנייה נשמרה':'הסימנייה נמחקה');
  (mark?resume:save.hidden?menu.querySelector('input'):save).focus({preventScroll:true})
 }
 save.onclick=()=>{const here=current();if(here)update(here)};
 clear.onclick=()=>update(null);
 resume.onclick=()=>{
  settle();
  const target=destination(items.find(x=>x.id===mark.id));
  if(!target){refresh();return}
  menu.close();
  jumped=true;bar.classList.remove('tucked');
  scrollBy(0,target.getBoundingClientRect().top-102);
  active()
 };
 new MutationObserver(()=>{if(menu.open){refresh();menu.scrollTop=0}}).observe(menu,{attributes:true,attributeFilter:['open']});
 return refresh
}
