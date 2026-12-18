import sys, html, json
import xml.etree.ElementTree as ET
root = ET.fromstring(open(sys.argv[1]).read())
blocks = [b for b in root if b.tag != 'gap']

def inline(el):
    out = []
    for t in el:
        if t.tag == 'text':
            s = html.escape(t.text or '')
            for c in t:
                s += render_mark(c)
                s += html.escape(c.tail or '')
            out.append(s)
        elif t.tag in ('date','mention'):
            out.append(html.escape(t.get('value') or t.get('name') or ''))
    return ''.join(out)

def render_mark(c):
    inner = html.escape(c.text or '') + ''.join(render_mark(x)+html.escape(x.tail or '') for x in c)
    if c.tag == 'bold': return '<strong>'+inner+'</strong>'
    if c.tag == 'italic': return '<em>'+inner+'</em>'
    if c.tag == 'link': return '<a href="'+html.escape(c.get('href',''))+'">'+inner+'</a>'
    return inner

def block(b, top=False):
    if b.tag == 'paragraph':
        h = b.get('heading')
        body = inline(b)
        if h: return f'<h{int(h)}>{body}</h{int(h)}>'
        return f'<p>{body}</p>' if body.strip() else ''
    if b.tag == 'list':
        tag = 'ol' if b.get('kind') == 'ordered' else 'ul'
        items = ''.join('<li>' + ''.join(block(x) for x in li) + '</li>' for li in b if li.tag=='listItem')
        return f'<{tag}>{items}</{tag}>'
    if b.tag == 'table':
        rows = []
        for r in b:
            cells = ''.join(('<th>' if c.get('header')=='true' else '<td>') + ''.join(inline(p) for p in c) + ('</th>' if c.get('header')=='true' else '</td>') for c in r)
            rows.append('<tr>'+cells+'</tr>')
        return '<table>'+''.join(rows)+'</table>'
    if b.tag == 'horizontalRule': return '<hr>'
    return ''

# split by h2
sections = {}
cur = None
for b in blocks:
    if b.tag=='paragraph' and b.get('heading')=='2':
        cur = inline(b); sections[cur]=[]; continue
    if cur is not None: sections[cur].append(b)
out = {k: ''.join(block(b) for b in v) for k,v in sections.items()}
json.dump(out, open(sys.argv[2],'w'))
for k,v in out.items(): print(k, len(v))
