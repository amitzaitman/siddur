function israelMorning(){
 const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Jerusalem',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
 return ['year','month','day'].map(t=>parts.find(p=>p.type===t).value).join('-')
}
// Sunset in Jerusalem, within a few minutes. It only decides what is offered first.
function sunset(date){
 const start=Date.parse(date+'T00:00:00Z'),rad=Math.PI/180,lat=31.78*rad,lon=35.21;
 const n=Math.floor(start/86400000-10957+.5)-lon/360,M=(357.5291+.98560028*n)%360;
 const L=(M+1.9148*Math.sin(M*rad)+.02*Math.sin(2*M*rad)+282.9372)%360;
 const noon=10957.5+n+.0053*Math.sin(M*rad)-.0069*Math.sin(2*L*rad),tilt=Math.asin(Math.sin(L*rad)*.39795);
 return (noon+Math.acos((Math.sin(-.833*rad)-Math.sin(lat)*Math.sin(tilt))/(Math.cos(lat)*Math.cos(tilt)))/rad/360)*86400000
}
function daysAfter(date,n){return new Date(Date.parse(date+'T00:00:00Z')+n*86400000).toISOString().slice(0,10)}
function morning(date){
 const i=(Date.parse(date+'T00:00:00Z')-Date.UTC(2024,0,1))/86400000;
 if(!(i>=0&&i<9862))return null;
 const [months,events,reads]=luach;
 let k=i,j=i;
 while(!months[k])k--;
 while(!events[j])j--;
 const words=months[k].split(' '),days='א׳ ב׳ ג׳ ד׳ ה׳ ו׳ ז׳ ח׳ ט׳ י׳ י״א י״ב י״ג י״ד ט״ו ט״ז י״ז י״ח י״ט כ׳ כ״א כ״ב כ״ג כ״ד כ״ה כ״ו כ״ז כ״ח כ״ט ל׳'.split(' ');
 const dayOfMonth=days.indexOf(words[0])+i-k+1,month=words.slice(1,-1).join(' ');
 words[0]=days[dayOfMonth-1];
 const [event,f]=events[j],day=(i+1)%7+1;
 return {date:words.join(' '),dayOfMonth,month,event,day,flags:f,portion:reads[i]||0};
}
// Weekday customs. Lamnatzeach, El Erech Apayim, Beit Yaakov and Mizmor Letodah
// follow the instructions printed in the siddur. Tachanun follows Orach Chaim 131.
// Independence Day and Jerusalem Day are kept without tachanun or lamnatzeach.
// Where practice varies it stays visible and is reported as 'varies'.
function customs(cal){
 const {dayOfMonth:n,month:m,event,day,flags:f}=cal;
 const av9=event==='ט׳ באב',erevKippur=m==='תשרי'&&n===9,erevPesach=m==='ניסן'&&n===14;
 const adar=m.startsWith('אדר')&&(n===14||n===15);
 const festive=!!(f&(8|64|128|256))||av9||erevKippur||erevPesach||adar;
 // Independence Day moves away from Friday, Shabbat and Monday (5 Iyar rule since 2004).
 const independence=m==='אייר'&&(n===5&&![6,7,2].includes(day)||(n===3||n===4)&&day===5||n===6&&day===3);
 const national=independence||m==='אייר'&&n===28;
 const none=festive||national||m==='ניסן'||m==='שבט'&&n===15||m==='אייר'&&n===18||m==='סיון'&&n<=7||
  m==='אב'&&n===15||m==='אלול'&&n===29||m==='תשרי'&&n>=9&&n<=23;
 const varies=!none&&(m==='אייר'&&n===14||m==='סיון'&&n>=8&&n<=12||m==='תשרי'&&n>=24);
 return {
  tachanun:none?'no':varies?'varies':'yes',
  lamnatzeach:!festive&&!national,
  // Rema 604:2. When Yom Kippur is on Shabbat it is said on Friday morning.
  avinu:!!(f&20)&&!av9&&!(erevKippur&&day!==6),
  todah:!(erevPesach||m==='ניסן'&&f&64),
  hallel:!!(f&(8|64|128))
 }
}
const services={shacharit:'שחרית',mincha:'מנחה',maariv:'ערבית',mazon:'ברכת המזון'};
const restDay=cal=>cal.day===7||!!(cal.flags&32);
// The Hebrew day of a service. An evening belongs to the day that begins with it.
function serviceDay(service,date,evening){return service==='maariv'||service==='mazon'&&evening?daysAfter(date,1):date}
// Mincha has the customs of its day, and also leaves out what is not said on the eve of the next one.
function afternoon(date,cal,rule){
 const next=morning(daysAfter(date,1)),{dayOfMonth:n,month:m,event,day,flags:f}=cal;
 const erevKippur=m==='תשרי'&&n===9,av9=event==='ט׳ באב';
 let tachanun=rule.tachanun;
 if(day===6)tachanun='no';
 // Before Rosh Hashana and before the eve of Yom Kippur it is said in the afternoon.
 else if(tachanun!=='no'&&next&&!(m==='אלול'&&n===28)&&!(m==='תשרי'&&n===8)){
  const then=customs(next).tachanun,national=next.month==='אייר'&&![1,14,18].includes(next.dayOfMonth);
  if(then==='no')tachanun=national?'varies':'no'
 }
 const avinu=!!(f&20)&&!av9&&!erevKippur&&day!==6;
 return {tachanun,avinu:avinu&&next&&next.flags&256?undefined:avinu}
}
// Values for the names in src/conditions.json. A name that is left out is undecided,
// and the text that depends on it stays visible.
function weekdayContext(cal,{choice='',purimDay=14,chazan=false}={}){
 const f=cal.flags,rule=customs(cal);
 // In Israel the mention of rain starts before the request for rain (7 Cheshvan).
 const winter=!!(f&1),cholHamoed=!!(f&64);
 const purim=!!(f&256)&&cal.dayOfMonth===purimDay,mondayThursday=[2,5].includes(cal.day);
 const context={
  fullSiddur:false,chazan,leaderText:chazan,
  winter,rain:winter&&cal.month!=='תשרי'&&(cal.month!=='חשון'||cal.dayOfMonth>=7),
  tenDays:!!(f&4),roshChodesh:!!(f&8),fast:!!(f&16),chanukah:!!(f&128),
  cholHamoed,pesach:cholHamoed&&cal.month==='ניסן',sukkot:cholHamoed&&cal.month==='תשרי',
  purim,torahReading:(f&256)&&!purim?mondayThursday:!!cal.portion,
  tachanun:choice?choice==='yes':rule.tachanun!=='no',
  lamnatzeach:rule.lamnatzeach,avinuMalkeinu:rule.avinu,mizmorLetodah:rule.todah,
  mondayThursday
 };
 for(let i=1;i<=6;i++)context['day'+i]=i===cal.day;
 return context
}
// date is the Hebrew day of the service, see serviceDay(). Without a date, the full siddur.
function dayContext(service,date,options={}){
 const cal=date?morning(date):null,chazan=!!options.chazan,context={fullSiddur:true,chazan,leaderText:true};
 for(const name in services)context[name]=name===service;
 if(!cal)return context;
 const {dayOfMonth:n,month:m,event,day,flags:f}=cal;
 const omer=m==='ניסן'&&n>15?n-15:m==='אייר'?n+15:m==='סיון'&&n<6?n+44:0;
 const counted={omer:omer>0};
 for(let i=1;i<=49;i++)counted['omer'+i]=i===omer;
 // The weekday siddur has no text for Shabbat and festivals, except for the count and the blessings after a meal.
 if(restDay(cal)&&(service!=='mazon'||event==='יום כיפור'))return service==='maariv'?{...context,...counted}:context;
 Object.assign(context,weekdayContext(cal,options),counted);
 const av9=event==='ט׳ באב',yomTov=!!(f&32);
 if(service==='mincha'){
  const rule=afternoon(date,cal,customs(cal));
  if(!options.choice)context.tachanun=rule.tachanun!=='no';
  context.avinuMalkeinu=rule.avinu
 }
 const before=morning(daysAfter(date,-1));
 const afterRest=service==='maariv'&&!!before&&restDay(before);
 const week=[0,1,2,3,4,5].map(i=>morning(daysAfter(date,i)));
 const shabbatEnds=afterRest&&day===1&&!week.some(c=>c&&c.flags&32);
 const special=!!(f&(8|64))||yomTov;
 return Object.assign(context,{
  musaf:service==='shacharit'&&!!(f&(8|64)),
  nachem:service==='mincha'&&av9,
  motzaei:afterRest,ataKadosh:shabbatEnds,vihiNoam:shabbatEnds&&!av9,
  ledavid:m==='אלול'||m==='אב'&&n===30||m==='תשרי'&&n<=21,
  shabbat:day===7,yomTov,
  shiva:day===7||yomTov||(customs(cal).tachanun==='varies'?undefined:customs(cal).tachanun==='no'),
  yaaleh:special,
  shavuot:event==='שבועות',sheminiAtzeret:event==='שמיני עצרת',roshHashana:event==='ראש השנה',
  migdol:day===7||special
 })
}
const dayNames=['','ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'];
function dateText(cal,evening){
 if(!cal)return 'בחירת תאריך';
 const name=cal.day===7?'שבת':(evening?'':'יום ')+dayNames[cal.day];
 return [evening?'אור ל'+(cal.day===7?'':'יום ')+name:name,cal.date,cal.flags&8?'ראש חודש':'',cal.event].filter(Boolean).join(' · ')
}
// The additions of the day in a service, in a few words.
function additions(service,c){
 if(c.fullSiddur)return [];
 const amida=service!=='mazon';
 return [
  service==='maariv'&&c.motzaei?'אתה חוננתנו':'',
  c.nachem?'נחם':'',service==='mincha'&&c.fast?'עננו':'',
  !amida&&c.shabbat?'רצה':'',
  (amida?c.roshChodesh||c.cholHamoed:c.yaaleh)?'יעלה ויבוא':'',
  c.chanukah||c.purim?'על הנסים':''
 ].filter(Boolean)
}
function omerText(c){
 const i=[...Array(50).keys()].find(i=>i&&c['omer'+i]);
 if(!i)return '';
 const tens='יכלמ'[Math.floor(i/10)-1]||'',ones='אבגדהוזחט'[i%10-1]||'';
 const letters=i===15?'טו':i===16?'טז':tens+ones;
 return (letters.length>1?letters[0]+'״'+letters[1]:letters+'׳')+' לעומר'
}
// The date now in Israel, whether the sun has set there, and the time of day.
function israelNow(){
 const date=israelMorning(),now=Date.now(),set=sunset(date);
 const hour=Number(new Intl.DateTimeFormat('en-GB',{timeZone:'Asia/Jerusalem',hour:'2-digit',hourCycle:'h23'}).format(now));
 return {date,evening:now>=set,late:hour<4,noon:hour>=12}
}
// After midnight the evening service still belongs to the evening before.
function defaultDate(service){const {date,late}=israelNow();return service==='maariv'&&late?daysAfter(date,-1):date}
let service='shacharit',openDay=()=>{};
function setupToday(){
 const el=id=>document.getElementById(id),date=el('morningDate'),mode=el('dayMode'),desc=el('todayDesc'),field=el('portion'),choice=el('tachanunChoice');
 const conditional=conditionalNodes(document.querySelector('main')),purimDay=el('purimDay'),evening=el('afterSunset');
 const kaddish=el('s13_17'),title=kaddish.textContent;
 if(recall('siddur-purim')==='15')purimDay.value='15';
 // The leader's mode marks what is said aloud and adds the repetition of the Amidah.
 const leader=el('chazan'),leaderKey='siddur-chazan-v1';
 let chazan=recall(leaderKey)==='on',activeDate=defaultDate(service),enabled=recall('shacharit-mode')!=='all';
 date.value=activeDate;
 function apply(){
  const night=service==='maariv'||service==='mazon'&&evening.checked;
  const day=date.value?serviceDay(service,date.value,evening.checked):null,cal=day?morning(day):null,d=cal?.day,f=cal?.flags||0;
  const morningService=service==='shacharit',supplications=morningService||service==='mincha';
  const work=cal&&(!restDay(cal)||service==='mazon'&&cal.event!=='יום כיפור'),auto=enabled&&work;
  const context=dayContext(service,enabled?day:null,{choice:supplications?choice.value:'',purimDay:Number(purimDay.value),chazan});
  const rule=auto?{...customs(cal),...(service==='mincha'?afternoon(day,cal,customs(cal)):{})}:null,said=context.tachanun;
  // Both Adar dates are flagged in the table. Only the local Purim has a special reading.
  const r=!morningService?0:auto&&(f&256)&&!context.purim?0:cal?.portion||0;
  const hide=hiddenNodes(conditional,context);
  document.body.classList.toggle('chazan',chazan);
  leader.setAttribute('aria-pressed',String(chazan));el('chazanHint').hidden=!chazan;el('repeatHint').hidden=!supplications;
  choice.parentElement.hidden=!supplications;evening.parentElement.hidden=service!=='mazon';
  el('songLink').hidden=!morningService;
  choice.disabled=!auto;
  purimDay.parentElement.hidden=!(auto&&f&256);
  const name=context.musaf?'חצי קדיש':title;
  (kaddish.querySelector('button')||kaddish).textContent=name;
  document.querySelector('#order a[href="#s13_17"]').textContent=name;
  for(const n of document.querySelectorAll('.omitted'))n.classList.remove('omitted');
  hide.forEach(n=>n.classList.add('omitted'));
  el('songLink').href=auto?'#day'+d:'#s15_0';
  for(const a of document.querySelectorAll(':is(header,dialog,main) a[href^="#"]'))a.classList.toggle('omitted',hide.has(el(a.hash.slice(1))));
  field.value=auto&&r>0?String(r):'';field.onchange();
  el('dateLine').textContent=dateText(cal,night);
  mode.textContent=enabled?'הצגת הסידור המלא':'התאמה לתאריך';
  mode.setAttribute('aria-pressed',String(enabled));
  const extra=additions(service,context);
  desc.textContent=!enabled?'כל החלופות מוצגות לבחירה ידנית.':!work?'הסידור מיועד לימי חול. מוצג הנוסח המלא ללא סינון.':(service==='mazon'?extra:[
   context.winter?'משיב הרוח':'מוריד הטל',context.rain?'טל ומטר':'ברכה',
   context.tenDays?'עשרת ימי תשובה':'',...extra,service==='maariv'?omerText(context):'',r>0?field.selectedOptions[0].textContent:''
  ]).filter(Boolean).join(' · ');
  const amidah=service!=='mazon';
  if(auto){
   if(supplications)desc.textContent+=' · '+(said?'תחנון':'ללא תחנון')+(choice.value?' (בחירה ידנית)':rule.tachanun==='varies'?' (המנהגים חלוקים)':'');
   if(service==='mincha'&&rule.avinu===undefined)desc.textContent+=' · אבינו מלכנו לפי המנהג';
   if(morningService&&rule.hallel)desc.textContent+=context.roshChodesh||context.cholHamoed?' · הלל ומוסף אינם כלולים':' · הלל אינו כלול בסידור';
   if(r<0)desc.textContent+=' · יש לבדוק את קריאת היום בחומש';
   if(morningService&&!r&&context.torahReading)desc.textContent+=' · יש לבחור את פרשת השבוע';
   if(amidah&&cal.event==='ט׳ באב')desc.textContent+=' · אין כאן סדר מלא לתשעה באב';
  }
  el('readHint').textContent=r<0&&auto?'הקריאה המיוחדת ליום זה אינה כלולה. אין להשתמש בקריאה השבועית הרגילה.':'בחירה ידנית זמינה לכל פרשה, לראש חודש ולתענית ציבור רגילה.';
  el('readingLink').hidden=!morningService||!!(auto&&(!context.torahReading||r<0));
  el('dayPanel').open=false;
  document.dispatchEvent(new Event('calendar-applied'));
  if(opened&&location.hash&&hide.has(el(location.hash.slice(1))))history.replaceState(null,'','#'+service);
 }
 // Leave the full siddur and any manual choice, and follow the date again.
 function followDate(){enabled=true;choice.value='';remember('shacharit-mode',null);update()}
 function update(){settle();apply();el('todayBox').scrollIntoView()}
 leader.onclick=()=>{
  settle();
  const line=scrollY>150?lineAt(102):null,restore=keepLine(line);
  let head=line;
  while(head&&head.parentElement!==book)head=head.parentElement;
  while(head&&!head.dataset.tier)head=head.previousElementSibling;
  chazan=!chazan;
  remember(leaderKey,chazan?'on':'off');
  // A reading chosen by hand stays when only the mode changes.
  const reading=field.value;
  apply();
  if(field.value!==reading){field.value=reading;field.onchange()}
  showBar();
  if(!line)return;
  if(line.offsetHeight){restore();return}
  // The line belongs to the other mode. Stay in its prayer, or in the same blessing of the other Amidah.
  const twin=id=>el(id.endsWith('repeat')?id.replace('repeat','s8_0'):id.startsWith('r_')?id.slice(2):'r_'+id);
  const place=head&&[head,twin(head.id)].find(h=>h?.offsetHeight);
  (place||el(({mincha:'m_',maariv:'a_'}[service]||'')+'s8_0')).scrollIntoView()
 };
 mode.onclick=()=>{enabled=!enabled;remember('shacharit-mode',enabled?'date':'all');update()};
 // A manual choice (a brit, a bridegroom, a house of mourning) holds for one date only.
 choice.onchange=()=>{apply();el('dayPanel').open=true};
 purimDay.onchange=()=>{
  remember('siddur-purim',purimDay.value);
  apply();el('dayPanel').open=true
 };
 date.onchange=()=>{if(date.validity.valid&&date.value)followDate()};
 document.querySelector('header a[href="#todayBox"]').onclick=()=>{el('dayPanel').open=true};
 el('resetDay').onclick=()=>{date.value=activeDate=defaultDate(service);evening.checked=israelNow().evening;followDate()};
 evening.onchange=()=>{apply();el('dayPanel').open=true};
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&date.value===activeDate&&defaultDate(service)!==activeDate){date.value=activeDate=defaultDate(service);choice.value='';apply()}});
 // Opening a service follows today again.
 openDay=name=>{
  service=name;
  const today=defaultDate(name);
  if(date.value!==today)choice.value='';
  date.value=activeDate=today;evening.checked=israelNow().evening;
  apply()
 };
 apply()
}
