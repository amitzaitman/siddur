// The home screen, and the way from an address to a service. The address decides what is open:
// none is the home screen, the name of a service opens it, and the id of a prayer opens its service there.
const page=document.documentElement,openedKey='siddur-service-v1',places=new Map();
let opened=null,fromStart=false;
function goHome(){location.hash?location.hash='':route()}
function paintHome(){
 const {date,evening,late,noon}=israelNow(),el=id=>document.getElementById(id);
 const suggested=evening||late?'maariv':noon?'mincha':'shacharit';
 const day=evening?daysAfter(date,1):date,cal=morning(day);
 el('homeDate').textContent=cal?dateText(cal,evening):'';
 el('homeNote').textContent=cal&&restDay(cal)?'שחרית, מנחה וערבית כאן הן לימות החול':'';
 const options={purimDay:Number(el('purimDay').value)};
 for(const a of document.querySelectorAll('.services a')){
  const name=a.dataset.open,context=dayContext(name,serviceDay(name,defaultDate(name),evening),options);
  const words=additions(name,context);
  if(name==='maariv'&&context.omer)words.push(omerText(context));
  a.href='#'+name;
  a.classList.toggle('now',name===suggested);
  a.querySelector('span').textContent=words.join(' · ')
 }
}
function openService(name){
 opened=name;
 finish();release(pieces);
 openDay(name);remember(openedKey,name);
 for(const e of document.querySelectorAll('.serviceName'))e.textContent=services[name];
 document.querySelector('.serviceTitle').textContent=services[name]+(name==='mazon'?'':' לחול');
 document.querySelector('.brand').setAttribute('aria-label',services[name]+' · למסך הבית');
 strip.scrollLeft=0;marked=undefined
}
function route(){
 const id=decodeURIComponent(location.hash.slice(1)),target=document.getElementById(id);
 const wasHome=page.classList.contains('home');
 const inside=target?.closest('main')?target:null;
 // A prayer has its service on its heading. The day box and the notes about the edition belong to all of them.
 let block=inside;
 while(block&&block.parentElement!==book)block=block.parentElement;
 while(block&&!block.dataset.service&&block.matches(':not(#todayBox,footer)'))block=block.previousElementSibling;
 const last=recall(openedKey);
 const name=Object.hasOwn(services,id)?id:block?.dataset.service||(inside?opened||(Object.hasOwn(services,last)?last:'shacharit'):null);
 if(!name){
  document.querySelectorAll('dialog[open]').forEach(d=>d.close());
  page.classList.add('home');page.classList.remove('reading');
  paintHome();scrollTo(0,0);return
 }
 const changed=name!==opened,start=fromStart;
 fromStart=false;
 page.classList.add('reading');page.classList.remove('home');
 if(changed||start)openService(name);
 const place=wasHome&&!start&&places.get(name);
 if(changed||wasHome)showBar();
 if(place!==undefined&&place!==false){settle();scrollTo(0,place)}
 else if(inside){
  if(changed||wasHome||waiting.length){settle();inside.scrollIntoView()}
 }else{
  if(changed||start)postpone();
  document.getElementById('todayBox').scrollIntoView()
 }
 active()
}
function setupHome(){
 // Earlier editions kept a reading bookmark.
 remember('siddur-bookmark-v1',null);
 for(const a of document.querySelectorAll('.services a'))a.onclick=()=>{fromStart=true};
 addEventListener('hashchange',route);
 // Remember where a service was left, for a step back from the home screen.
 addEventListener('scroll',()=>{if(opened&&location.hash&&page.classList.contains('reading')&&!page.classList.contains('loading'))places.set(opened,scrollY)},{passive:true});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&page.classList.contains('home'))paintHome()});
 paintHome()
}
