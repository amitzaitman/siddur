// Choices are kept on the device. Storage can be blocked, and then they last until a reload.
function recall(key){try{return localStorage.getItem(key)}catch{return null}}
function remember(key,value){try{value===null?localStorage.removeItem(key):localStorage.setItem(key,value)}catch{}}
// The book is one long page. Laying out all of it at once freezes a phone, so at first
// only the blocks near the screen are laid out and the rest follow in short steps.
// settle() completes the work at once. Call it before anything that needs exact positions.
const book=document.querySelector('main');
const pieces=[...book.children].filter(e=>e.matches('.deep,.old,article'));
let waiting=[],stepTimer=0,lastScroll=0,ownScroll=-1;
// The first line below the bars. Whole blocks are skipped without looking inside them.
function lineAt(edge,selector='.l,h2,h3,small'){
 for(const block of book.children){
  if(!block.offsetHeight||block.getBoundingClientRect().bottom<=edge)continue;
  if(block.matches(selector))return block;
  const line=[...block.querySelectorAll(selector)].find(e=>e.offsetHeight&&e.getBoundingClientRect().bottom>edge);
  if(line)return line
 }
}
// Remember where a line is. The function returned puts it back there after a change.
function keepLine(line=lineAt(102)){
 const y=line?.getBoundingClientRect().top;
 return ()=>{if(line?.offsetHeight){const d=line.getBoundingClientRect().top-y;if(d){scrollBy(0,d);ownScroll=scrollY}}}
}
function release(list){for(const e of list)e.classList.remove('later')}
function finish(){
 clearTimeout(stepTimer);waiting=[];held=null;
 document.documentElement.classList.remove('settling')
}
function settle(){
 if(!waiting.length)return;
 const restore=keepLine(),list=waiting;
 finish();release(list);restore()
}
// Text below the screen first, in reading order, then the text above it from the nearest up.
// Text above moves the page, so it waits until the reader stops scrolling. One line is held
// until the reader scrolls, so that rounding does not add up. Every step has a fixed cost
// for the whole page, so the steps are few, and each is sized to take about a tenth of a second.
let batch=16,held=null,heldAt=0;
function step(){
 const start=performance.now();
 let i=waiting.findIndex(e=>e.getBoundingClientRect().top>=innerHeight);
 if(i<0&&start-lastScroll<200){stepTimer=setTimeout(step,200);return}
 if(!held||lastScroll>heldAt){held=keepLine();heldAt=start}
 release(waiting.splice(i<0?Math.max(0,waiting.length-batch):i,batch));
 held();
 const took=performance.now()-start;
 batch=Math.round(Math.min(80,Math.max(8,batch*Math.min(2,Math.max(.5,60/took)))));
 if(waiting.length)stepTimer=setTimeout(step,50);else finish()
}
// Postpone everything that is far from the screen (beyond the margin in which a browser lays
// out postponed blocks by itself, which would move the line being read), run a change, and continue when ready.
function relayout(change,ready){
 const restore=keepLine();
 const far=pieces.filter(e=>{
  const r=e.getBoundingClientRect();
  return r.height&&(r.bottom< -4*innerHeight||r.top>4*innerHeight)
 });
 // An earlier change may still be waiting for blocks that are now near.
 const near=waiting.filter(e=>!far.includes(e));
 finish();release(near);
 if(CSS.supports('content-visibility','auto')){
  waiting=far;
  for(const e of far)e.classList.add('later');
  document.documentElement.classList.add('settling')
 }
 change();restore();
 const mine=waiting;
 Promise.resolve(ready?.()).catch(()=>{}).then(()=>{
  if(mine!==waiting)return;
  if(!waiting.length){restore();finish();return}
  restore();held=restore;heldAt=performance.now();stepTimer=setTimeout(step,50)
 })
}
addEventListener('scroll',()=>{if(Math.abs(scrollY-ownScroll)>1)lastScroll=performance.now()},{passive:true});
document.addEventListener('click',e=>{if(e.target.closest?.('a[href^="#"]'))settle()},true);
// At the top of a service, the first blocks are enough to fill the screen.
function postpone(){
 if(!CSS.supports('content-visibility','auto'))return;
 waiting=pieces.filter(e=>!e.matches('.omitted,.userHidden')).slice(12);
 for(const e of waiting)e.classList.add('later');
 document.documentElement.classList.add('settling');
 stepTimer=setTimeout(step,50)
}
addEventListener('beforeprint',settle);
