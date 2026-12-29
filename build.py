"""Build a self-contained reader with Python 3.9+ from trusted local sources."""
import base64, json, re
from pathlib import Path
from html import escape

root = Path(__file__).resolve().parent
def read(name):
    return (root / 'src' / name).read_text(encoding='utf8')

def render(b):
    kind = b['type']
    if kind == 'markup':
        return b['html']
    if kind == 'paragraph':
        return '<p></p>'
    if kind == 'layout':
        assert b['mode'] in ('deep','old')
        return '<div class="'+b['mode']+'">'
    text = b['text']  # trusted inline emphasis and Hebrew name spans
    if kind == 'line':
        cls = 'l'
        if 'indent' in b:
            cls += ' d'+str(int(b['indent']))
        cls += {None:'','opening':' seal-start','closing':' seal-end'}[b.get('role')]
        return f'<div class="{cls}">{text}</div>'
    tag = {'note':'small','heading':'h3'}[kind]
    return f'<{tag}>{text}</{tag}>'

def embed(match):
    data = (root / match[0]).read_bytes()
    return 'data:font/ttf;base64,' + base64.b64encode(data).decode()

sections = json.loads(read('prayers.json'))
seen = set()
content = []
for section in sections:
    key = section['id']
    if key in seen:
        raise ValueError(key)
    seen.add(key)
    content.append('<h2 id="'+escape(key)+'">'+section['title']+'</h2>')
    content.extend(map(render,section['blocks']))
css = re.sub(r'fonts/[\w-]+\.ttf',embed,read('style.css'))
scripts = ''.join('<script>'+read(name+'.js')+'\n</script>' for name in
                  ('luach','calendar','visibility','settings'))
page = read('reader.html').replace('{{STYLE}}',css).replace('{{PRAYERS}}',''.join(content)).replace('{{SCRIPTS}}',scripts)
(root/'Shacharit.html').write_text(page,encoding='utf8')
print('Shacharit.html',len(sections),'sections')
