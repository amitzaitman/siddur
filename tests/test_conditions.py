"""Check the condition engine, its vocabulary and the validation in build.py."""
from playwright.sync_api import sync_playwright
from common import launch, open_reader, reader
from pathlib import Path
import json, sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import build

known = json.loads((root/'src/conditions.json').read_text(encoding='utf8'))
layout = lambda mode, **extra: {'type':'layout','mode':mode,**extra}
close = {'type':'markup','html':'</div>'}
part = lambda *blocks, **extra: {'id':'x','title':'x','blocks':list(blocks),**extra}

build.validate(part(layout('deep',when='!winter && (rain || purim)'),close,layout('old',when='!winter && (rain || purim)'),close),known)
for bad in (part(when='wintr'), part(when='winter &&'), part(when='winter rain'), part(when='winter & rain'), part(when=''),
            part({'type':'line','text':'<span data-when="tenDay">שלום</span>'}),
            part(layout('deep',when='winter'),close,layout('old'),close),
            part(layout('deep')), part(close),
            part({'type':'markup','html':'</div>','when':'winter'}),
            part({'type':'explain','summary':'x','blocks':[{'type':'note','text':'x','when':'wintr'}]}),
            part({'type':'markup','html':'<aside>x</aside>'}),
            part({'type':'note','text':'x','always':True}), part({'type':'note','text':'x','peak':True}),
            part(intro=[{'type':'note','text':'x'},{'type':'note','text':'x','always':True}])):
    try:
        build.validate(bad,known)
    except ValueError:
        continue
    raise AssertionError(bad)

used = set(build.SERVICES)  # The build adds the service to every condition.
assert used == {'shacharit','mincha','maariv','mazon'}
# A block of one service is left out of the others, and a layout takes its lines along.
mixed = part({'type':'note','text':'1'},layout('deep',service='mincha'),{'type':'line','text':'2'},close,{'type':'note','text':'3','service':'shacharit maariv'})
for name, want in {'shacharit':'13','mincha':'12','maariv':'13'}.items():
    assert ''.join(b.get('text','') for b in build.for_service(mixed,name)['blocks']) == want, name
try:
    build.for_service(part({'type':'note','text':'x','service':'musaf'}),'mincha')
    raise AssertionError('unknown service')
except ValueError:
    pass
for section in build.load_sections():
    for holder in [section]+section.get('intro',[])+section['blocks']:
        for condition in [holder.get('when',''),*build.re.findall('data-when="([^"]*)"',holder.get('text',''))]:
            used.update(build.re.findall(r'\w+',condition))
assert used == set(known), used ^ set(known)

with sync_playwright() as api:
    browser = launch(api)
    page, _ = open_reader(browser,url=reader.as_uri()+'#shacharit')
    # yes, no and an undecided name
    for expression, want in {'y':True,'n':False,'u':None,'!n':True,'!u':None,'y && u':None,'n && u':False,'u && n':False,
                             'y || u':True,'u || y':True,'n || u':None,'!(y && n)':True,'n && n || y':True,
                             'n && (n || y)':False,'!n && y':True}.items():
        got = page.evaluate("e=>{const v=evaluate(e,{y:true,n:false});return v===undefined?null:v}",expression)
        assert got == want, (expression,got,want)
    ordinary = page.evaluate("Object.keys(dayContext('shacharit','2024-01-01'))")
    assert set(ordinary) == set(known), set(ordinary) ^ set(known)
    # No unresolved alternatives on a weekday, even on special reading days.
    assert page.evaluate("""names=>{
      for(let i=0;i<9862;i++){
        const date=new Date(Date.UTC(2024,0,1+i)).toISOString().slice(0,10);
        const cal=morning(date);
        if(cal.day===7||cal.flags&32)continue;
       for(const service in services){
        const ctx=dayContext(service,date),open=names.filter(key=>typeof ctx[key]!=='boolean');
        // Only two customs are left open: Psalms before the meal, and Avinu Malkeinu on the eve of Purim.
        if(open.some(key=>key!=='shiva'&&!(service==='mincha'&&key==='avinuMalkeinu'&&cal.event==='תענית אסתר')))return false;
        if(ctx.fullSiddur)return false;
        if(ctx.tenDays!==(cal.month==='תשרי'&&cal.dayOfMonth<=10))return false;
        if(ctx.cholHamoed!==(ctx.pesach||ctx.sukkot)||ctx.pesach&&ctx.sukkot)return false;
       }
      }
      return true
    }""",list(known))
    # Text added to a prayer does not move the conditions to other text.
    moved = page.evaluate("""()=>{
     const main=document.querySelector('main'),names=nodes=>[...nodes].map(n=>n.textContent).sort().join('|');
     const context=dayContext('shacharit','2024-01-01'),before=names([...hiddenNodes(conditionalNodes(main),context)].filter(n=>n.textContent));
     for(const id of ['s8_7','s8_53','s8_81','s13_3','day2'])document.getElementById(id).after(document.createElement('aside'));
     const after=[...hiddenNodes(conditionalNodes(main),context)].filter(n=>n.textContent);
     return before.length>0&&names(after)===before}""")
    assert moved
    browser.close()
print('conditions OK')
