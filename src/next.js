// A button that offers the next stop of the prayer. One number, its strength, decides how
// visible it is: scrolling on raises it, scrolling back and time lower it. So a fast swipe shows
// the button at once, a gentle one faintly, and a slow drag not at all.
function setupNext(){
 const stops=[
  ['s0_0','ברכות השחר'],['s5_0','הודו'],['s5_12','ברוך שאמר'],['s5_18','אשרי'],['s6_0','ישתבח'],
  ['s7_0','ברכו'],['s7_16','קריאת שמע'],['s8_0','עמידה'],['repeat','חזרת הש״ץ'],['s9_0','תחנון'],
  ['s10_0','אבינו מלכנו'],['s12_0','קריאת התורה'],['s13_0','אשרי ובא לציון'],['s15_0','שיר של יום'],
  ['s18_0','קוה'],['s19_0','עלינו']
 ].map(([id,name])=>({head:document.getElementById(id),name}));
 const box=document.getElementById('next'),[back,go]=box.querySelectorAll('button'),label=go.querySelector('b');
 // Where the scrolling began, and the places left by the jumps since then.
 let start=0,places=[];
 let next,strength=0,last=scrollY,ticked=0,ticking=false;

 // The first quarter does not show, so that a single move of the page does not flash.
 // Above 1.25 the button is full, and the rest is the time until it fades, in seconds.
 function show(value){
  strength=Math.max(0,value);
  if(!strength)places=[];
  const seen=Math.min(1,Math.max(0,strength-.25));
  box.style.opacity=seen;box.inert=seen<.5;
  if(strength&&!ticking){ticking=true;ticked=performance.now();requestAnimationFrame(tick)}
 }
 function tick(now){
  const passed=Math.min(.1,(now-ticked)/1000);
  ticking=false;
  // The button waits for a keyboard user who has reached it.
  show(box.querySelector(':focus-visible')?strength:strength-passed)
 }
 // The stop being read and the one after it, among those that are shown today.
 function around(){
  const shown=stops.filter(s=>s.head.offsetHeight);
  const i=shown.findLastIndex(s=>s.head.getBoundingClientRect().top<131);
  // The last stops may be too near the end of the page to reach the top of the screen.
  const end=scrollY+innerHeight>=document.documentElement.scrollHeight-2;
  return [shown[i],end?undefined:shown[i+1]]
 }
 function paint(){
  next=around()[1];
  back.hidden=!places.length;go.hidden=!next;
  if(next)label.textContent=next.name
 }
 function jump(move){
  move();showBar();
  start=last=scrollY;paint();show(6)
 }
 go.onclick=()=>jump(()=>{
  const y=scrollY;
  settle();places.push(start+scrollY-y);
  next.head.scrollIntoView()
 });
 back.onclick=()=>jump(()=>scrollTo(0,places.pop()));
 document.addEventListener('calendar-applied',()=>show(0));
 addEventListener('scroll',()=>{
  const d=scrollY-last;last=scrollY;
  // The page moved itself to keep the text in place.
  if(Math.abs(scrollY-ownScroll)<=1){start+=d;return}
  if(!strength){
   // The Amidah is not interrupted.
   if(['s8_0','repeat'].includes(around()[0]?.head.id))return;
   start=scrollY-d
  }
  show(Math.min(Math.max(4,strength),strength+Math.min(.25,Math.max(-.25,2.5*d/innerHeight))));
  if(strength)paint()
 },{passive:true})
}
setupNext();
