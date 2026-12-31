"""Build a self-contained reader with Python 3.9+ from trusted local sources."""
import base64, json, re
from pathlib import Path
from html import escape
from html.parser import HTMLParser

root = Path(__file__).resolve().parent
def read(name):
    return (root / 'src' / name).read_text(encoding='utf8')

def tagged(html, name, value):
    """Add a data attribute to the first element of an HTML fragment."""
    result, count = re.subn(r'^<(\w+)', lambda m: m[0]+' data-'+name+'="'+escape(value)+'"', html)
    if not count:
        raise ValueError('a condition must be on a block that opens an element')
    return result

HEBREW = '[\u0591-\u05bd\u05bf-\u05ea\u034f\u200d]+'
PARTS = ('opening','praise','request','reason','thanks','summary','seal')

def consonants(word):
    return re.sub('[\u0591-\u05bd\u05bf-\u05c7\u034f\u200d]','',word)

def plain(html):
    return re.sub('<[^>]*>','',html)

def analyse(section):
    """Turn the analysis fields into classes. No text is added to the prayer.

    part: the role of a line in the blessing, up to the next line with a part.
    parallel: first, next or inside a member of a group of parallel lines.
    leadWords: roots that recur in the prayer, with their unpointed forms.
    """
    def vocabulary(scope):
        leads = scope.get('leadWords', [])
        if len(leads) > 2:
            raise ValueError('more than two leading roots')
        return {form:i+1 for i,lead in enumerate(leads) for form in lead['forms']}, {'deep':set(),'old':set(),None:set()}

    def check_forms():
        if found['deep'] | found[None] != set(forms) or found['old'] != found['deep']:
            raise ValueError('leading words are missing or differ between the layouts')

    forms, found = vocabulary(section)
    outer = None
    part = container = None
    blocks = section['blocks']
    result = []
    def adjacent(index, step):
        # Verse breaks can separate matching clauses, but never cross a layout or note.
        j = index + step
        if 0 <= j < len(blocks) and blocks[j]['type'] == 'paragraph':
            j += step
        return blocks[j].get('parallel') if 0 <= j < len(blocks) else None

    for i, source in enumerate(blocks):
        b = dict(source)
        result.append(b)
        # Each selectable Torah reading has its own pair of motifs. The blessings
        # before and after the reading share the section's vocabulary.
        if 'leadWords' in b:
            if outer or not b.get('html','').startswith('<template '):
                raise ValueError('local leading words belong on a reading template')
            outer = forms, found
            forms, found = vocabulary(b)
        if outer and '</template>' in b.get('html',''):
            check_forms()
            forms, found = outer
            outer = None
        if b['type'] == 'layout':
            part, container = None, b['mode']
        elif b['type'] == 'note':
            part = container = None
        elif b['type'] == 'markup' and re.search('</(article|div)>',b['html']):
            part = None
            if '</div>' in b['html']:
                container = None
        if b['type'] != 'line':
            if 'part' in b or 'parallel' in b:
                raise ValueError('analysis belongs on a line')
            continue
        classes = []
        if 'part' in b:
            if b['part'] not in PARTS:
                raise ValueError('unknown part: '+b['part'])
            if part and part != b['part']:
                classes.append('part-start')
            part = b['part']
        if part:
            classes.append('part-'+part)
        if 'parallel' in b:
            place = b['parallel']
            before, after = adjacent(i, -1), adjacent(i, 1)
            if place not in ('first','next','inside') or place != 'first' and not before:
                raise ValueError('a parallel group must begin with first')
            last = after not in ('next','inside')
            if place == 'first' and last:
                raise ValueError('a parallel group needs two members')
            classes += ['par','par-'+place]+(['par-last'] if last else [])
        def mark(match):
            form = consonants(plain(match[0]))
            level = forms.get(form)
            if not level:
                return match[0]
            found[container].add(form)
            return f'<span class="lead lead{level}">{match[0]}</span>'
        if forms:
            # In an acrostic the first letter has its own emphasis: <em>X</em>YZ.
            b['text'] = re.sub(f'<(em|strong)>{HEBREW}</\\1>{HEBREW}',mark,b['text'])
            b['text'] = ''.join(piece if piece.startswith('<') else re.sub(HEBREW,mark,piece)
                                for piece in re.split('(<[^>]*>)',b['text']))
        b['classes'] = classes
    check_forms()
    return result

def render(b):
    html = render_plain(b)
    return tagged(html,'when',b['when']) if 'when' in b else html

def spoken(blocks):
    """The letters that the leader says aloud, for comparing the two layouts."""
    return re.sub('[^א-ת]','',''.join(plain(b['text']) for b in blocks if b.get('aloud')))

def for_repetition(blocks):
    """Copy the blocks of a prayer for the leader's repetition.

    Study notes, explanations and links are left out. A block with "repeat": false belongs
    only to the silent prayer, and a string there replaces its condition.
    """
    result, inside = [], False
    for source in blocks:
        b = dict(source)
        repeat = b.pop('repeat', None)
        html = b.get('html','')
        if re.search('.<(aside|nav|details)|</details>.',html,re.S):
            raise ValueError('a note, a list of links or an explanation needs a block of its own')
        inside = inside or html.startswith('<details')
        skip = inside or repeat is False or html.startswith(('<aside','<nav'))
        if '</details>' in html:
            inside = False
        if skip:
            continue
        if repeat:
            b['when'] = repeat
        if 'text' in b:
            # The asterisk points to a personal prayer that is not part of the repetition.
            b['text'] = b['text'].replace('*','')
        result.append(b)
    return result

def add_repetition(sections):
    """Build the repetition of the Amidah from the silent one, so that the text is kept once."""
    by_id = {s['id']:s for s in sections}
    result = []
    for section in sections:
        ids = section.get('repeats', [])
        if not ids:
            result.append(section)
            continue
        opening = for_repetition(by_id[ids[0]]['blocks'])
        result.append({**section,'blocks':section['blocks']+opening})
        for key in ids[1:]:
            source = by_id[key]
            result.append({**source,'id':'r_'+key,'when':section['when'],'blocks':for_repetition(source['blocks'])})
    return result

def render_plain(b):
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
        if b.get('cantillated'):
            cls += ' taam'
        if b.get('peak'):
            cls += ' peak'
        cls += ''.join(' '+c for c in b.get('classes',[]))
        if b.get('aloud'):
            text = '<span class="aloud">'+text+'</span>'
        return f'<div class="{cls}">{text}</div>'
    tag = {'note':'small','heading':'h3'}[kind]
    return f'<{tag}>{text}</{tag}>'

def embed(match):
    data = (root / match[0]).read_bytes()
    return 'data:font/ttf;base64,' + base64.b64encode(data).decode()

def declarations(css, selector):
    """The declarations of a one-line rule, for a second rule with the same look."""
    found = re.findall('^'+re.escape(selector)+r'\{(.*)\}$',css,flags=re.M)
    if len(found) != 1:
        raise ValueError('style.css needs exactly one rule for '+selector)
    return found[0]

def check_condition(text, known):
    """Accept names from conditions.json joined with !, &&, || and parentheses."""
    tokens = re.findall(r'\w+|&&|\|\||[!()]|\S', text)
    names = [t for t in tokens if re.fullmatch(r'\w+', t)]
    unknown = sorted(set(names) - set(known))
    if unknown:
        raise ValueError('unknown condition: '+', '.join(unknown))
    words = {'!':'not','&&':'and','||':'or','(':'(',')':')'}
    try:
        compile(' '.join('x' if t in names else words[t] for t in tokens), text, 'eval')
    except (KeyError, SyntaxError):
        raise ValueError('bad condition: '+text) from None

class Balance(HTMLParser):
    """Check that a prayer closes every element that it opens."""
    def __init__(self, known):
        super().__init__()
        self.open = []
        self.known = known
    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key == 'data-when':
                check_condition(value or '', self.known)
        if tag not in ('hr','br'):
            self.open.append(tag)
    def handle_startendtag(self, tag, attrs):
        pass
    def handle_endtag(self, tag):
        if not self.open or self.open.pop() != tag:
            raise ValueError('unbalanced </'+tag+'>')

def validate(section, known):
    try:
        blocks = section.get('intro',[])+section['blocks']
        for holder in [section]+blocks:
            if 'when' in holder:
                check_condition(holder['when'], known)
            if holder.get('repeat'):
                check_condition(holder['repeat'], known)
            for mark in ('aloud','peak'):
                if mark in holder and holder['type'] != 'line':
                    raise ValueError('only a line can be marked as '+mark)
        # The two layouts hold the same text, so they need the same condition and the same marks.
        layouts = [i for i, b in enumerate(blocks) if b['type'] == 'layout']
        def inside(i):
            end = next((j for j in range(i,len(blocks)) if '</div>' in blocks[j].get('html','')),len(blocks))
            return blocks[i:end]
        for i, j in zip(layouts[::2], layouts[1::2]):
            deep, old = blocks[i], blocks[j]
            if (deep['mode'], old['mode']) != ('deep','old'):
                continue
            if deep.get('when') != old.get('when'):
                raise ValueError('deep and old layouts have different conditions')
            if spoken(inside(i)) != spoken(inside(j)):
                raise ValueError('deep and old layouts mark different words as said aloud')
        analyse(section)
        for part in ('intro','blocks'):
            balance = Balance(known)
            balance.feed(''.join(map(render,section.get(part,[]))))
            balance.close()
            if balance.open:
                raise ValueError('unclosed <'+balance.open[-1]+'> in '+part)
    except ValueError as error:
        raise ValueError(section['id']+': '+str(error)) from None

def load_sections():
    """Load src/prayers/<id>.json in the order given by index.json."""
    index = json.loads(read('prayers/index.json'))
    listed = {entry['id'] for entry in index}
    found = {p.stem for p in (root / 'src' / 'prayers').glob('*.json')} - {'index'}
    if listed != found:
        raise ValueError('index.json does not match files: '+', '.join(sorted(listed ^ found)))
    known = json.loads(read('conditions.json'))
    result = []
    for entry in index:
        section = json.loads(read('prayers/'+entry['id']+'.json'))
        if (section['id'], section['title']) != (entry['id'], entry['title']):
            raise ValueError('id or title differs from index.json: '+entry['id'])
        validate(section, known)
        result.append(section)
    return result

# The look of a heading follows its role. A station opens a stage of the service.
# A part names a step inside a continuous prayer, so it stays small and to the side.
# Every other heading names a prayer of its own.
HEADING_STATIONS = set("""
    s-5_0 s-2_0 s0_0 s3_0 s5_0 s7_0 s7_16 s8_0 repeat s9_0 s12_0 s13_0 s15_0 s18_0 s19_0
""".split())
HEADING_PARTS = set("""
    s1_7 s7_15 s7_22 s7_23 s7_24 s7_26
    s8_1 s8_7 s8_33 s8_39 s8_41 s8_43 s8_45 s8_48 s8_53 s8_61 s8_63 s8_69 s8_71 s8_73
    s8_75 s8_77 s8_81 s8_91 s8_115 s8_121
    s12_17 s13_3 s13_5 s18_1 s18_2
""".split())

def main():
    sections = add_repetition(load_sections())
    seen = set()
    content = []
    for section in sections:
        key = section['id']
        if key in seen:
            raise ValueError(key)
        seen.add(key)
        tag = 'h'+str(section.get('level',2))
        role = key.removeprefix('r_')
        tier = 'station' if role in HEADING_STATIONS else 'part' if role in HEADING_PARTS else 'own'
        heading = f'<{tag} id="{escape(key)}" data-tier="{tier}">{section["title"]}</{tag}>'
        html = ''.join(map(render,section.get('intro',[])))+heading+''.join(map(render,analyse(section)))
        content.append(tagged(html,'scope',section.get('when','')))
    unknown = (HEADING_STATIONS | HEADING_PARTS) - seen
    if unknown:
        raise ValueError('unknown heading: '+', '.join(sorted(unknown)))
    style = read('style.css')
    css = re.sub(r'fonts/[\w-]+\.ttf',embed,style)
    basic = re.sub(r'\{\{([^{}]+)\}\}',lambda m:declarations(style,m[1]),read('basic.css'))
    # The menu lists the repetition by the names of the blessings, without points.
    links = ''.join(f'<a href="#{s["id"]}">{consonants(s["title"])}</a>' for s in sections if s['id'].startswith('r_'))
    scripts = ''.join('<script>'+read(name+'.js')+'\n</script>' for name in
                      ('luach','conditions','render','calendar','bookmark','visibility','settings'))
    page = read('reader.html').replace('{{STYLE}}',css).replace('{{BASIC}}',basic).replace('{{REPEAT}}',links).replace('{{PRAYERS}}',''.join(content)).replace('{{SCRIPTS}}',scripts)
    # The offline copy and the GitHub Pages homepage are the same document.
    document = page.encode('utf8')
    for name in ('Shacharit.html', 'index.html'):
        (root/name).write_bytes(document)
    print('Shacharit.html, index.html',len(sections),'prayers')

if __name__ == '__main__':
    main()
