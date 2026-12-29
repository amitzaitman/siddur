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
// Independence Day and Jerusalem Day are kept without tachanun.
// Where practice varies it stays visible and is reported as 'varies'.
function customs(cal){
 const {dayOfMonth:n,month:m,event,day,flags:f}=cal;
 const av9=event==='ט׳ באב',erevKippur=m==='תשרי'&&n===9,erevPesach=m==='ניסן'&&n===14;
 const adar=m.startsWith('אדר')&&(n===14||n===15);
 const festive=!!(f&(8|64|128|256))||av9||erevKippur||erevPesach||adar;
 // Independence Day moves away from Friday, Shabbat and Monday (5 Iyar rule since 2004).
 const independence=m==='אייר'&&(n===5&&![6,7,2].includes(day)||(n===3||n===4)&&day===5||n===6&&day===3);
 const none=festive||independence||m==='אייר'&&n===28||m==='ניסן'||m==='שבט'&&n===15||m==='אייר'&&n===18||m==='סיון'&&n<=7||
  m==='אב'&&n===15||m==='אלול'&&n===29||m==='תשרי'&&n>=9&&n<=23;
 const varies=!none&&(m==='אייר'&&n===14||m==='סיון'&&n>=8&&n<=12||m==='תשרי'&&n>=24);
 return {
  tachanun:none?'no':varies?'varies':'yes',
  lamnatzeach:!festive,
  // Rema 604:2. When Yom Kippur is on Shabbat it is said on Friday morning.
  avinu:!!(f&20)&&!av9&&!(erevKippur&&day!==6),
  todah:!(erevPesach||m==='ניסן'&&f&64),
  hallel:!!(f&(8|64|128))
 }
}
function setupToday(){
 const el=id=>document.getElementById(id),date=el('morningDate'),mode=el('dayMode'),desc=el('todayDesc'),song=el('s15_0'),field=el('portion'),choice=el('tachanunChoice');
 let activeDate=israelMorning(),enabled=true;
 try{enabled=localStorage.getItem('shacharit-mode')!=='all'}catch{}
 date.value=activeDate;
 const before=(a,b)=>{let list=[];for(let n=el(a);n&&n!==el(b);n=n.nextElementSibling)list.push(n);return list};
 const slice=(id,start,end)=>{let n=el(id).nextElementSibling,q=[];for(let i=0;i<=end;i++,n=n.nextElementSibling)if(i>=start)q.push(n);return q};
 const sections={
   dew:slice('s8_1',12,13),wind:slice('s8_1',14,15),dry:slice('s8_53',2,3),rain:slice('s8_53',4,5),
   rosh:slice('s3_22',5,7),ten:[...slice('s6_0',4,6),...slice('s8_1',3,5),...slice('s8_91',17,19),...slice('s8_115',2,4)],
   yaale:slice('s8_81',2,9),festival:slice('s8_81',6,7),miracles:slice('s8_91',6,14),purim:slice('s8_91',12,14),
   avinu:before('s10_0','s11_0'),long:before('s11_0','s11_20'),reading:before('s12_0','s13_0'),returning:[el('s13_24').previousElementSibling,...before('s13_24','s14_0')],
   psalm:before('s16_0','s17_0'),
   todah:before('s5_14','s5_16').slice(0,3),
   // The instruction to say half kaddish stays: it is said with or without tachanun.
   tachanun:[...before('s9_0','s10_0'),...before('s11_20','s11_26').slice(0,-1)],
   erech:slice('s12_0',1,2),lamnatzeach:[el('s13_3').previousElementSibling,...before('s13_3','s13_5').slice(0,-1)],
   tefilah:slice('s14_0',1,2),yaakov:before('s14_0','s15_0'),
   mournTachanun:slice('s17_0',5,8),mournNone:slice('s17_0',8,11)
 };
 // Avinu Malkeinu prints separate lines for the ten days and for fast days.
 let variant='';sections.avinuTen=[];sections.avinuFast=[];
 for(const n of sections.avinu){
  if(n.tagName==='SMALL')variant=n.textContent.startsWith('בתענית')?'avinuFast':'avinuTen';
  else if(!n.textContent.normalize('NFD').replace(/[^א-ת]/g,'').match(/^אבינומלכנו(חדשעלינו|ברךעלינו|כתבנו|זכרנול)/))variant='';
  if(variant)sections[variant].push(n)
 }
 const g=el('s8_1');for(let x=g.nextElementSibling;x&&x.id!=='s8_20';x=x.nextElementSibling)if(x.textContent.startsWith('בעשי')&&x.nextElementSibling.textContent.startsWith('מִי'))sections.ten.push(x,x.nextElementSibling,x.nextElementSibling.nextElementSibling);
 for(let id of ['s8_33','s8_63'])sections.ten.push(...slice(id,3,5));
 for(let i=1;i<=6;i++){
   const q=before('day'+i,i===6?'hoshienu':'day'+(i+1));
   if(i<6)q.pop();
   sections['day'+i]=[el('day'+i).previousElementSibling,...q];
 }
 function apply(){
  const cal=morning(date.value),d=cal?.day,f=cal?.flags||0,r=cal?.portion||0;
  const work=cal&&d!==7&&!(f&32),auto=enabled&&work,normal=auto&&!(f&(64|256))&&cal.event!=='ט׳ באב';
  const hide=new Set(),skip=(key,yes)=>{if(yes)sections[key].forEach(n=>hide.add(n))};
  const rule=auto?customs(cal):null,said=rule&&(choice.value?choice.value==='yes':rule.tachanun!=='no');
  choice.disabled=!auto;
  if(auto){
   skip('tachanun',!said);skip('long',!said||![2,5].includes(d));skip('tefilah',!said);
   skip('mournTachanun',!said);skip('mournNone',said);
   for(const key of ['erech','lamnatzeach','yaakov'])skip(key,!rule.lamnatzeach);
   skip('avinu',!rule.avinu);skip('avinuTen',!(f&4));skip('avinuFast',f&4);skip('todah',!rule.todah);
   for(let i=1;i<=6;i++)skip('day'+i,i!==d);
   if(normal){
    skip('dew',f&1);skip('wind',!(f&1));skip('dry',f&2);skip('rain',!(f&2));
    skip('rosh',!(f&8));skip('psalm',!(f&8));skip('yaale',!(f&8));skip('festival',true);
    skip('miracles',!(f&128));skip('purim',true);skip('ten',!(f&4));
    skip('reading',!r);skip('returning',!r);
    if(f&4)for(const id of ['s8_33','s8_63'])hide.add(slice(id,2,2)[0]);
   }
  }
  for(const n of document.querySelectorAll('.omitted'))n.classList.remove('omitted');
  hide.forEach(n=>n.classList.add('omitted'));
  el('songLink').href=auto?'#day'+d:'#s15_0';
  for(const a of document.querySelectorAll('a[href^="#"]'))a.classList.toggle('omitted',hide.has(el(a.hash.slice(1))));
  song.nextElementSibling.classList.toggle('omitted',!!auto);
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
 function update(){apply();el('todayBox').scrollIntoView()}
 mode.onclick=()=>{enabled=!enabled;try{localStorage.setItem('shacharit-mode',enabled?'date':'all')}catch{}update()};
 // A manual choice (a brit, a bridegroom, a house of mourning) holds for one date only.
 choice.onchange=()=>{apply();el('dayPanel').open=true};
 date.onchange=()=>{if(date.validity.valid&&date.value){enabled=true;choice.value='';update()}};
 document.querySelector('header a[href="#todayBox"]').onclick=()=>{el('dayPanel').open=true};
 el('resetDay').onclick=()=>{date.value=activeDate=israelMorning();enabled=true;choice.value='';try{localStorage.removeItem('shacharit-mode')}catch{}update()};
 document.addEventListener('visibilitychange',()=>{if(!document.hidden&&date.value===activeDate&&israelMorning()!==activeDate){date.value=activeDate=israelMorning();choice.value='';apply()}});
 apply()
}
