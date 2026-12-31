
const portion=document.getElementById('portion'),weekly=document.getElementById('weekly');
portion.onchange=()=>{const tpl=document.getElementById('reading'+portion.value);weekly.replaceChildren();if(tpl)weekly.append(tpl.content.cloneNode(true))};

function toggleNotes(){
settle();
const el=lineAt(110);
const y=el?.getBoundingClientRect().top;
const hidden=document.body.classList.toggle('quiet');
document.getElementById('mode').setAttribute('aria-pressed',String(!hidden));
if(el)scrollBy(0,el.getBoundingClientRect().top-y);
}

const sizeKey='siddur-size-v2';
function displaySize(){
 const n=parseFloat(getComputedStyle(document.body).getPropertyValue('--size'));
 document.getElementById('fontValue').textContent=n;
 const buttons=document.querySelectorAll('.stepper button');
 buttons[0].disabled=n<=15;buttons[1].disabled=n>=39;return n;
}
function openDisplay(){displaySize();paintLeading();document.getElementById('options').showModal()}
function size(d){
 const n=Math.min(39,Math.max(15,displaySize()+d));
 relayout(()=>{document.body.style.setProperty('--size',n+'px');displaySize()});
 try{localStorage.setItem(sizeKey,String(n))}catch{}
}
// Line spacing in percent of the design's own spacing. At 90 the points still clear the line above.
const leadingKey='siddur-leading-v1';
let spacing=100;
function paintLeading(){
 const box=document.getElementById('leading'),[less,more]=box.querySelectorAll('button');
 document.body.style.setProperty('--leading',String(spacing/100));
 box.querySelector('output').textContent=spacing+'%';
 less.disabled=spacing<=90;more.disabled=spacing>=150
}
function leading(d){
 spacing=Math.min(150,Math.max(90,spacing+10*d));relayout(paintLeading);
 try{localStorage.setItem(leadingKey,String(spacing))}catch{}
}
try{const n=Number(localStorage.getItem(leadingKey));if(n>=90&&n<=150&&n%10===0)spacing=n}catch{}
paintLeading();
try{
 let n=Number(localStorage.getItem(sizeKey));
 if(!n){
  // Phones used to open at 24 and now open at 19. Keep an earlier choice in the same proportion.
  n=Number(localStorage.getItem('siddur-size'));
  if(n&&getComputedStyle(document.body).getPropertyValue('--phone'))n=Math.max(15,Math.round(n*19/24))
 }
 if(n>=15&&n<=39)document.body.style.setProperty('--size',n+'px')
}catch{}
document.querySelectorAll('.chapter').forEach(c=>c.addEventListener('toggle',()=>{if(c.open)document.querySelectorAll('.chapter').forEach(d=>{if(c!==d)d.open=false})}));document.querySelectorAll('dialog a').forEach(a=>a.onclick=()=>document.querySelector('dialog').close());
// On a phone a single layout block can span many screens. Find the same
// passage by counting letters, since line breaks differ between layouts.
function layoutLine(line){
 const block=line.closest('.deep,.old');
 if(!block||block.offsetHeight)return line;
 const other=block.matches('.deep')?block.nextElementSibling:block.previousElementSibling;
 if(!other?.matches('.old,.deep'))return;
 const length=el=>el.textContent.replace(/[^א-ת]/g,'').length;
 let offset=0;
 for(const row of block.querySelectorAll('.l')){
  if(row===line)break;
  offset+=length(row)
 }
 let target;
 for(const row of other.querySelectorAll('.l')){
  target=row;
  offset-=length(row);
  if(offset<0)break
 }
 return target
}
function phonePosition(){
 if(!getComputedStyle(document.body).getPropertyValue('--phone'))return;
 const edge=document.querySelector('header').getBoundingClientRect().bottom;
 const line=[...document.querySelectorAll('main .l,main h2,main h3,main small,#todayBox')]
  .find(el=>el.getBoundingClientRect().bottom>edge);
 if(!line)return;
 const top=line.getBoundingClientRect().top;
 return ()=>{
  const target=layoutLine(line);
  if(target?.offsetHeight)scrollBy(0,target.getBoundingClientRect().top-top)
 }
}
function switchDepth(){
settle();
const restore=phonePosition();
let anchor=!restore&&[...document.querySelectorAll('main .deep,main .old,main h2,main h3')].filter(x=>x.offsetHeight&&x.getBoundingClientRect().top<165).pop();
let y=anchor?anchor.getBoundingClientRect().top:0,old=document.body.classList.toggle('classic');
let btn=document.querySelector('#depth');btn.setAttribute('aria-pressed',String(!old));paintLayers();
if(restore)restore();
else if(anchor){if(!anchor.offsetHeight)anchor=old?anchor.nextElementSibling:anchor.previousElementSibling;scrollBy(0,anchor.getBoundingClientRect().top-y)}
}
// Layers that show the structure of the text. Structure and parallels need separate
// lines, so they are available only in the deep layout.
const layerButtons=[...document.querySelectorAll('[data-layer]')],layersKey='siddur-layers-v1';
function paintLayers(){
 const classic=document.body.classList.contains('classic');
 for(const b of layerButtons){
  b.setAttribute('aria-pressed',String(document.body.classList.contains('show-'+b.dataset.layer)));
  b.disabled=classic&&b.dataset.layer!=='leads'
 }
}
try{for(const name of JSON.parse(localStorage.getItem(layersKey)||'[]'))if(layerButtons.some(b=>b.dataset.layer===name))document.body.classList.add('show-'+name)}catch{}
for(const b of layerButtons)b.onclick=()=>{
 settle();
 const line=lineAt(102);
 const y=line?.getBoundingClientRect().top;
 document.body.classList.toggle('show-'+b.dataset.layer);paintLayers();
 try{localStorage.setItem(layersKey,JSON.stringify(layerButtons.filter(x=>x.getAttribute('aria-pressed')==='true').map(x=>x.dataset.layer)))}catch{}
 if(line)scrollBy(0,line.getBoundingClientRect().top-y)
};
paintLayers();
const bar=document.querySelector('body>header'),strip=bar.querySelector('section');
const tabs=[...strip.querySelectorAll('a')];
const heads=[...document.querySelectorAll('main>h2,main>#todayBox')];
// Each shortcut covers the text from its heading up to the next shortcut that is shown.
const starts=tabs.map(t=>heads.indexOf(document.getElementById(t.hash.slice(1))));
const calm=matchMedia('(prefers-reduced-motion:reduce)');
let marked;
function active(){
 const current=heads.findLastIndex(x=>x.offsetHeight&&x.getBoundingClientRect().top<131);
 const tab=tabs.findLast((t,i)=>starts[i]<=Math.max(0,current)&&t.offsetWidth)||tabs.find(t=>t.offsetWidth);
 if(tab===marked)return;
 for(const t of tabs){
  t.classList.toggle('on',t===tab);
  if(t===tab)t.setAttribute('aria-current','location');else t.removeAttribute('aria-current')
 }
 const first=!marked;marked=tab;
 if(!tab)return;
 const a=tab.getBoundingClientRect(),b=strip.getBoundingClientRect();
 strip.scrollBy({left:a.left+a.width/2-b.left-b.width/2,behavior:first||calm.matches?'auto':'smooth'})
}
// Reading on hides the whole header. Scrolling back a little, following a link or reaching the top shows it.
// Moves made by the page itself, and moves of a whole screen, are not reading.
let turn=0,seen=0,jumped=false;
function tuck(){
 const y=scrollY,d=y-seen;seen=y;
 if(jumped||y<150||Math.abs(d)>innerHeight*.8){jumped=false;bar.classList.remove('tucked');turn=y;return}
 if(Math.abs(y-ownScroll)<=1){turn+=d;return}
 // The bounce at the end of the page is not scrolling back.
 if(y+innerHeight>=document.documentElement.scrollHeight-2){turn=y;return}
 const down=!bar.classList.contains('tucked');
 // Measure from the furthest point reached in the other direction.
 turn=down?Math.min(turn,y):Math.max(turn,y);
 if(down?y-turn>40:turn-y>30){
  // Closing a menu returns the focus to its button, which would keep the header in view.
  if(down&&bar.contains(document.activeElement))document.activeElement.blur();
  bar.classList.toggle('tucked',down);turn=y
 }
}
addEventListener('click',e=>{
 if(!e.target.closest?.('a[href^="#"]'))return;
 jumped=true;bar.classList.remove('tucked')
});
strip.addEventListener('wheel',e=>{
 if(Math.abs(e.deltaY)<=Math.abs(e.deltaX)||e.ctrlKey)return;
 e.preventDefault();strip.scrollLeft-=e.deltaY
},{passive:false});
const stylesList=['light','night'];
function paintLook(key){
 document.body.dataset.skin=key;
 document.querySelectorAll('.looks button').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.skin===key)))
}
// Designs of earlier versions give way to the light one.
let initial='light';
try{let saved=localStorage.getItem('siddur-layout');if(stylesList.includes(saved))initial=saved}catch{}
paintLook(initial);
async function changeLook(key){
 const anchor=lineAt(115,'h2,h3,.l,small,aside,summary');
 const y=anchor?.getBoundingClientRect().top;
 document.querySelectorAll('dialog[open]').forEach(d=>d.close());
 paintLook(key);
 try{localStorage.setItem('siddur-layout',key)}catch{}
 if(!currentFace)defaultFace();
 const adjust=()=>{if(anchor && document.body.dataset.skin===key)scrollBy(0,anchor.getBoundingClientRect().top-y)};
 adjust();await document.fonts.ready;adjust();active()
}
const faceButtons=[...document.querySelectorAll('button[data-face]')],faceKey='siddur-face-v1';
function paintFace(name){
 document.body.dataset.face=name;
 for(const b of faceButtons)b.setAttribute('aria-pressed',String(b.dataset.face===name))
}
{
 let saved;
 try{saved=localStorage.getItem(faceKey)}catch{}
 paintFace(faceButtons.some(b=>b.dataset.face===saved)?saved:'shofar')
}
for(const b of faceButtons)b.onclick=()=>{
 relayout(()=>paintFace(b.dataset.face),()=>document.fonts.ready);
 try{localStorage.setItem(faceKey,b.dataset.face)}catch{}
 if(!currentFace)defaultFace()
};
const filePicker=document.querySelector('#fontFile'),resetFont=document.querySelector('#fontReset'),fontState=document.querySelector('#fontState');
const storageKey='siddur-font-v1';
let currentFace;
async function defaultFace(){
 let available=false;
 try{available=(await document.fonts.load('24px LocalKoren','אָב')).length>0}catch{}
 fontState.textContent=available?'הדפדפן זיהה גופן קורן במכשיר.':'גופן התפילה הוא '+faceButtons.find(b=>b.dataset.face===document.body.dataset.face).textContent+'. גופן אישי מקבל עדיפות.';
}
async function setFace(data,name){
 const face=new FontFace('PersonalSiddur','url("'+data+'")');
 await face.load();settle();
 const restore=phonePosition();
 if(currentFace)document.fonts.delete(currentFace);
 document.fonts.add(face);currentFace=face;resetFont.hidden=false;
 restore?.();
 fontState.textContent='הגופן הפעיל הוא '+name;
}
async function initFace(){
 try{const f=JSON.parse(localStorage.getItem(storageKey));if(f){await setFace(f.data,f.name);return}}catch{}
 await defaultFace()
}
filePicker.onchange=async()=>{
 const file=filePicker.files[0];if(!file)return;
 filePicker.value='';
 try{
 const data=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.onerror=reject;reader.readAsDataURL(file)});
 await setFace(data,file.name);
 try{localStorage.setItem(storageKey,JSON.stringify({data,name:file.name}))}catch{fontState.textContent+=' · בחירה זו תקפה עד לרענון הדף.'}
 }catch{fontState.textContent='לא ניתן לקרוא את הגופן. אפשר לנסות קובץ WOFF2, WOFF, TTF או OTF.'}
};
resetFont.onclick=async()=>{
 settle();
 const restore=phonePosition();
 try{localStorage.removeItem(storageKey)}catch{}
 if(currentFace)document.fonts.delete(currentFace);
 currentFace=null;resetFont.hidden=true;
 restore?.();await defaultFace()
};
// Load the fonts of the text before it is shown, then lay out what is near the screen.
function textFonts(){
 const face=getComputedStyle(document.body).getPropertyValue('--face').trim();
 return Promise.allSettled([face,'prayer','Frank',...(face==='Hadasim'?['Shofar']:[])].map(f=>document.fonts.load('24px '+f,'אָ'))
  .concat(document.fonts.load('700 24px SiddurHeading','א')))
}
// Keep native HTML controls available in file previews that do not run scripts.
if(typeof document.getElementById('options').showModal==='function'){
 document.documentElement.classList.add('interactive');
 document.querySelectorAll('.basic').forEach(el=>el.remove())
}
setupToday();setupVisibility();
Promise.allSettled([initFace(),textFonts()]).then(()=>{
 const target=document.getElementById(location.hash.slice(1));
 // At the top of the book, the first blocks are enough to fill the screen.
 if(!target&&CSS.supports('content-visibility','auto')){
  waiting=pieces.filter(e=>!e.matches('.omitted,.userHidden')).slice(12);
  for(const e of waiting)e.classList.add('later');
  document.documentElement.classList.add('settling')
 }
 document.documentElement.classList.remove('loading');
 (target||document.getElementById('todayBox')).scrollIntoView();active();
 if(waiting.length)stepTimer=setTimeout(step,50)
});
onscroll=()=>{active();tuck()};
