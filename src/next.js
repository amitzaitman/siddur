// Scrolling fast toward the end offers the next stop of the prayer. Each jump offers the stop
// after it, so that several stops can be passed one tap at a time.
function setupNext(){
 const stops=[
  ['s0_0','ברכות השחר'],['s5_0','הודו'],['s5_12','ברוך שאמר'],['s5_18','אשרי'],['s6_0','ישתבח'],
  ['s7_0','ברכו'],['s7_16','קריאת שמע'],['s8_0','עמידה'],['repeat','חזרת הש״ץ'],['s9_0','תחנון'],
  ['s10_0','אבינו מלכנו'],['s12_0','קריאת התורה'],['s13_0','אשרי ובא לציון'],['s15_0','שיר של יום'],
  ['s18_0','קוה'],['s19_0','עלינו']
 ].map(([id,name])=>({head:document.getElementById(id),name}));
 const box=document.getElementById('next'),[back,go]=box.querySelectorAll('button'),label=go.querySelector('b');
 let next,timer=0;
 // Where the fast scrolling began, and the places left by the jumps since then.
 let origin=null,places=[];
 // Recent positions, and the last one at which the page moved slowly.
 let recent=[],slow=scrollY,last=scrollY;

 // The box fades by itself. Its buttons stay as they are until it is shown again.
 const offered=()=>box.classList.contains('on');
 function hide(){clearTimeout(timer);box.classList.remove('on');origin=null;places=[]}
 function stay(ms){
  clearTimeout(timer);
  timer=setTimeout(()=>box.querySelector(':focus-visible')?stay(ms):hide(),ms)
 }
 // The stop being read and the one after it, among those that are shown today.
 function around(){
  const shown=stops.filter(s=>s.head.offsetHeight);
  const i=shown.findLastIndex(s=>s.head.getBoundingClientRect().top<131);
  // The last stops may be too near the end of the page to reach the top of the screen.
  const end=scrollY+innerHeight>=document.documentElement.scrollHeight-2;
  return [shown[i],end?undefined:shown[i+1]]
 }
 function paint(after=around()[1]){
  next=after;
  if(!next){if(places.length)go.hidden=true;else hide();return}
  go.hidden=false;label.textContent=next.name
 }
 // A place is a line and its distance from the top of the screen.
 function place(y){
  const moved=scrollY-y,line=lineAt(102-moved);
  return line&&{line,top:line.getBoundingClientRect().top+moved}
 }
 function arrive(){recent=[];slow=last=scrollY;showBar();paint();if(offered())stay(8000)}
 go.onclick=()=>{
  if(!next?.head.offsetHeight){hide();return}
  const from=places.length?place(scrollY):origin;
  settle();
  if(from)places.push(from);
  back.hidden=!places.length;
  next.head.scrollIntoView();
  arrive()
 };
 back.onclick=()=>{
  const {line,top}=places.pop();
  settle();
  back.hidden=!places.length;
  if(line.offsetHeight)scrollBy(0,line.getBoundingClientRect().top-top);
  arrive()
 };
 document.addEventListener('calendar-applied',hide);
 addEventListener('scroll',()=>{
  const y=scrollY,now=performance.now(),d=y-last;last=y;
  // Moves made by the page itself, and moves of a whole screen, are not scrolling.
  if(Math.abs(y-ownScroll)<=1||Math.abs(d)>innerHeight*.8){recent=[];slow=y;return}
  recent.push({y:y-d,d,now});
  while(now-recent[0].now>600)recent.shift();
  if(Math.abs(y-recent[0].y)<innerHeight*.5)slow=recent[0].y;
  const steps=recent.filter(r=>now-r.now<=200).map(r=>r.d),travel=steps.reduce((a,b)=>a+b);
  if(offered()&&travel<-40){hide();return}
  // A swipe passes this at its start, and a slow drag does not. One large step is a move by the page.
  if(travel>=150&&travel-Math.max(...steps)>=75){
   if(!offered()){
    const [current,after]=around();
    // The Amidah is not interrupted.
    if(!after||current&&['s8_0','repeat'].includes(current.head.id))return;
    origin=place(slow);back.hidden=true;box.classList.add('on')
   }
   stay(3000)
  }
  if(!offered())return;
  paint();
  // The faster the scrolling, the sooner the button is fully shown.
  for(const fade of box.getAnimations())fade.playbackRate=Math.min(6,Math.max(1,travel/150))
 },{passive:true})
}
setupNext();
