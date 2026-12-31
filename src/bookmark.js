// Store a position within a prayer, independent of the date, font and screen size.
function setupBookmark(menu,items){
 const key='siddur-bookmark-v1',selector='.l,h2,h3';
 // Exclude new study notes from the block numbers stored by earlier editions.
 const blocks=item=>item.nodes?.filter(node=>!node.matches('aside.study'));
 const panel=document.createElement('div');
 panel.className='bookmark';
 panel.innerHTML=`
  <button class="resume"><bdi></bdi><span></span></button>
  <button class="editMark" aria-expanded="false" aria-controls="markActions">עריכה</button>
  <div role="status"></div>
  <div class="markActions" id="markActions">
   <button class="saveMark"><svg aria-hidden="true" width="16" height="19" viewBox="0 0 16 19" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round"><path d="M2 2H14V17L8 13L2 17Z"/></svg><span></span></button>
   <button class="clearMark">מחיקת סימנייה</button>
  </div>`;
 menu.querySelector('.prayerSearch').after(panel);
 const [resume,edit,save,clear]=panel.querySelectorAll('button');
 const actions=panel.querySelector('.markActions'),status=panel.querySelector('[role=status]');
 let mark=null,temporary=false;
 try{
  const data=JSON.parse(localStorage.getItem(key));
  if(items.some(x=>x.id===data?.id)&&Number.isInteger(data.block)&&Number.isInteger(data.row))mark=data
 }catch{}
 function current(){
  const edge=Math.max(bar.querySelector('nav').getBoundingClientRect().bottom,strip.getBoundingClientRect().bottom);
  if(document.getElementById('todayBox').getBoundingClientRect().bottom>edge)return;
  const line=lineAt(edge+12,selector);
  if(!line||line.getBoundingClientRect().top>=innerHeight)return;
  let block=line;
  while(block.parentElement!==book)block=block.parentElement;
  const item=items.find(x=>x.nodes?.includes(block));
  if(!item)return;
  return {id:item.id,block:blocks(item).indexOf(block),row:block===line?-1:[...block.querySelectorAll(selector)].indexOf(line),
   text:line.textContent.trim(),portion:block===weekly?portion.value:null}
 }
 // A saved phrase can now start mid-line or span several shorter lines.
 // Search only within its original block, without counting paired layouts twice.
 function savedLine(block){
  // The title of a prayer can change with the date.
  if(mark.row===-1)return block.id===mark.id||block.textContent.trim()===mark.text?block:null;
  if(mark.row<0||typeof mark.text!=='string'||!mark.text.trim())return;
  const rows=[...block.querySelectorAll(selector)];
  if(rows[mark.row]?.textContent.trim()===mark.text)return rows[mark.row];
  const normalize=text=>text.replace(/־/g,'־ ').trim().replace(/\s+/g,' ');
  const phrase=' '+normalize(mark.text)+' ';
  const lines=rows.filter(row=>!row.closest('.old')||block.matches('.old'));
  const words=lines.map(row=>normalize(row.textContent)+' ');
  const text=' '+words.join('');
  let at=text.indexOf(phrase);
  if(at<0||at!==text.lastIndexOf(phrase))return;
  for(const [i,part] of words.entries()){
   if(at<part.length)return lines[i];
   at-=part.length
  }
 }
 function destination(item){
  const block=blocks(item)?.[mark.block];
  if(!block||!item.h.offsetHeight||block.closest('.omitted,.userHidden'))return;
  if(block===weekly&&mark.portion!==portion.value)return;
  const line=savedLine(block);
  if(!line||line.closest('.omitted,.userHidden'))return;
  const target=layoutLine(line);
  if(target?.offsetHeight)return target
 }
 function editing(open){
  edit.setAttribute('aria-expanded',String(open));
  edit.textContent=open?'סיום':'עריכה';
  actions.hidden=!!mark&&!open
 }
 edit.onclick=()=>editing(actions.hidden);
 function refresh(){
  if(!menu.open)return;
  const here=current(),item=items.find(x=>x.id===mark?.id);
  editing(false);
  resume.hidden=edit.hidden=clear.hidden=!item;
  save.hidden=!here;
  panel.hidden=!here&&!item&&!temporary;
  save.querySelector('span').textContent=item?'העברה לכאן':'שמירת סימנייה';
  if(item){
   const target=destination(item);
   resume.disabled=!target;
   resume.querySelector('bdi').textContent=(target?'חזרה ל':'סימנייה · ')+item.title;
   resume.querySelector('span').textContent=target?(target===item.h?'':target.innerText.trim()):
    item.h.classList.contains('userHidden')?'הקטע מוסתר':'הקטע אינו מוצג כעת';
   if(here&&target&&here.id===mark.id){
    const block=blocks(item)[here.block];
    save.hidden=target===(here.row===-1?block:block.querySelectorAll(selector)[here.row])
   }
  }
  status.textContent=temporary?'השינוי יישמר עד לרענון בלבד':''
 }
 function store(next){
  mark=next;
  try{
   if(mark)localStorage.setItem(key,JSON.stringify(mark));else localStorage.removeItem(key);
   temporary=false
  }catch{temporary=true}
  refresh()
 }
 function update(next){
  store(next);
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
 // The menu of a heading saves the start of its prayer.
 return {
  refresh,store,
  get mark(){return mark},
  get temporary(){return temporary},
  isAt:item=>mark?.id===item.id&&mark.row===-1&&mark.block===blocks(item).indexOf(item.h),
  start:item=>({id:item.id,block:blocks(item).indexOf(item.h),row:-1,text:item.h.textContent.trim(),portion:null})
 }
}
