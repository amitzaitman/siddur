// A thin line at the side of the screen draws the whole prayer from top to bottom. It moves
// away from the edge as the prayer rises to the Amidah and returns after it. The dot is the reader.
function setupJourney(){
 // The height of the prayer at each of these places, and between them a turn toward the next.
 const stops=[['todayBox',0],['s5_0',1],['s7_0',2],['s8_0',3],['s9_0',3],['s13_0',2],['s15_0',1],['s18_0',0],['info',0]]
  .map(([id,height])=>({el:document.getElementById(id),height}));
 const svg=document.getElementById('journey'),[all,passed]=svg.querySelectorAll('path');
 const dot=svg.querySelector('circle'),cut=svg.querySelector('rect');
 let points=[],length=1;
 // The point of the line for a place in the prayer, from 0 to 1.
 function at(part){
  const i=Math.max(0,points.findLastIndex(p=>p.part<=part)),a=points[i],b=points[i+1]||a;
  const turn=a===b?0:((part-a.part)/(b.part-a.part))**3;
  return [4+3.5*(a.height+(b.height-a.height)*turn),part*svg.clientHeight]
 }
 function move(){
  if(!points.length)return;
  const [x,y]=at(Math.min(1,Math.max(0,scrollY/length)));
  dot.setAttribute('cx',x);dot.setAttribute('cy',y);cut.setAttribute('height',y)
 }
 function draw(){
  length=Math.max(1,document.documentElement.scrollHeight-innerHeight);
  // Headings stop below the header, as in active().
  points=stops.filter(s=>s.el.offsetHeight).map(s=>({height:s.height,part:(s.el.getBoundingClientRect().top+scrollY-131)/length}));
  svg.toggleAttribute('hidden',!points.length);
  if(!points.length)return;
  const line='M'+Array.from({length:161},(_,i)=>at(i/160).map(n=>n.toFixed(1))).join('L');
  all.setAttribute('d',line);passed.setAttribute('d',line);
  move()
 }
 new ResizeObserver(draw).observe(book);
 addEventListener('resize',draw);
 addEventListener('scroll',move,{passive:true})
}
setupJourney();
