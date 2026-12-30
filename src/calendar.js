function israelMorning(){
 const parts=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Jerusalem',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
 return ['year','month','day'].map(t=>parts.find(p=>p.type===t).value).join('-')
}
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
// Values for the names in src/conditions.json. A name that is left out is undecided,
// and the text that depends on it stays visible.
function dayContext(cal,choice=''){
 if(!cal||cal.day===7||cal.flags&32)return {fullSiddur:true};
 const f=cal.flags,rule=customs(cal);
 const context={
  fullSiddur:false,
  tachanun:choice?choice==='yes':rule.tachanun!=='no',
  lamnatzeach:rule.lamnatzeach,avinuMalkeinu:rule.avinu,mizmorLetodah:rule.todah,
  mondayThursday:[2,5].includes(cal.day)
 };
 for(let i=1;i<=6;i++)context['day'+i]=i===cal.day;
 // On these days the reader is told to check the rest of the order.
 if(isSpecial(cal))return context;
 return Object.assign(context,{
  winter:!!(f&1),rain:!!(f&2),tenDays:!!(f&4),roshChodesh:!!(f&8),chanukah:!!(f&128),
  cholHamoed:false,purim:false,torahReading:!!cal.portion
 })
}
function isSpecial(cal){return !!(cal.flags&(64|256))||cal.event==='ט׳ באב'}
function setupToday(){
 const el=id=>document.getElementById(id),date=el('morningDate'),mode=el('dayMode'),desc=el('todayDesc'),field=el('portion'),choice=el('tachanunChoice');
 const conditional=conditionalNodes(document.querySelector('main'));
 let activeDate=israelMorning(),enabled=true;
 try{enabled=localStorage.getItem('shacharit-mode')!=='all'}catch{}
 date.value=activeDate;
 function apply(){
  const cal=morning(date.value),d=cal?.day,f=cal?.flags||0,r=cal?.portion||0;
  const work=cal&&d!==7&&!(f&32),auto=enabled&&work,normal=auto&&!isSpecial(cal);
  const context=dayContext(auto?cal:null,choice.value),rule=auto?customs(cal):null,said=context.tachanun;
  const hide=hiddenNodes(conditional,context);
  choice.disabled=!auto;
  for(const n of document.querySelectorAll('.omitted'))n.classList.remove('omitted');
  hide.forEach(n=>n.classList.add('omitted'));
  el('songLink').href=auto?'#day'+d:'#s15_0';
  for(const a of document.querySelectorAll('a[href^="#"]'))a.classList.toggle('omitted',hide.has(el(a.hash.slice(1))));
  field.value=auto&&r>0?String(r):'';field.onchange();
  const dayName=['','ראשון','שני','שלישי','רביעי','חמישי','שישי','שבת'][d];
  el('dateLine').textContent=cal?[(d===7?'שבת':'יום '+dayName),cal.date,f&8?'ראש חודש':'',cal.event].filter(Boolean).join(' · '):'בחירת תאריך';
  mode.textContent=enabled?'הצגת הסידור המלא':'התאמה לתאריך';
  mode.setAttribute('aria-pressed',String(enabled));
  desc.textContent=!enabled?'כל החלופות מוצגות לבחירה ידנית.':!work?'הסידור מיועד לימי חול. מוצג הנוסח המלא ללא סינון.':!normal?'הותאמו שיר של יום, תחנון ולמנצח. יש לבדוק את שאר סדר היום המיוחד.':[(f&1?'משיב הרוח':'מוריד הטל'),(f&2?'טל ומטר':'ברכה'),r>0?field.selectedOptions[0].textContent:r<0?'קריאה מיוחדת · יש לעיין בחומש':''].filter(Boolean).join(' · ');
  if(auto){
   desc.textContent+=' · '+(said?'תחנון':'ללא תחנון')+(choice.value?' (בחירה ידנית)':rule.tachanun==='varies'?' (המנהגים חלוקים)':'');
   if(rule.hallel)desc.textContent+=' · הלל אינו כלול בסידור';
  }
  el('readHint').textContent=r<0&&auto?'הקריאה המיוחדת ליום זה אינה כלולה. אין להשתמש בקריאה השבועית הרגילה.':'בחירה ידנית זמינה לכל פרשה, לראש חודש ולתענית ציבור רגילה.';
  el('readingLink').hidden=!!(auto&&r<=0);
  el('dayPanel').open=false;
  if(auto&&r<0&&!normal)desc.textContent+=' · הקריאה המיוחדת אינה כלולה';
  document.dispatchEvent(new Event('calendar-applied'));
  if(location.hash&&hide.has(el(location.hash.slice(1))))history.replaceState(null,'',location.pathname);
 }
 function update(){settle();apply();el('todayBox').scrollIntoView()}
 mode.onclick=()=>{enabled=!enabled;try{localStorage.setItem('shacharit-mode',enabled?'date':'all')}catch{}update()};
 // A manual choice (a brit, a bridegroom, a house of mourning) holds for one date only.
 choice.onchange=()=>{apply();el('dayPanel').open=true};
 date.onchange=()=>{if(date.validity.valid&&date.value){enabled=true;choice.value='';update()}};
 document.querySelector('header a[href="#todayBox"]').onclick=()=>{el('dayPanel').open=true};
 el('resetDay').onclick=()=>{date.value=activeDate=israelMorning();enabled=true;choice.value='';try{localStorage.removeItem('shacharit-mode')}catch{}update()};
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&date.value===activeDate&&israelMorning()!==activeDate){date.value=activeDate=israelMorning();choice.value='';apply()}});
 apply()
}
