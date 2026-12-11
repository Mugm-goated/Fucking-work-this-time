from pathlib import Path
import sys, os
from datetime import datetime, timezone
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
TODAY=datetime.now(timezone.utc).strftime("%Y-%m-%d")
import requests,json,re,html,hashlib,csv,base64,io,zipfile
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse
from collections import Counter
from PIL import Image
name=sys.argv[1]
if name not in ('napoleonkicksass','butdaddyilovehim11'): raise SystemExit('Unknown blog')
R=Path('public')/name; (R/'media').mkdir(parents=True,exist_ok=True); (R/'raw').mkdir(exist_ok=True)
base=f'https://{name}.tumblr.com'
session=requests.Session()
session.mount('https://',HTTPAdapter(max_retries=Retry(total=3,backoff_factor=1,status_forcelist=[429,500,502,503,504])))
def get(url):
 r=session.get(url,timeout=45);r.raise_for_status();return r.content
def parse(b):return json.loads(b.decode().removeprefix('var tumblr_api_read = ').strip().rstrip(';'))
first=get(base+'/api/read/json?num=50&start=0'); (R/'raw/api-read-start-0.json').write_bytes(first)
d=parse(first); posts=d['posts'][:]
for start in range(50,d['posts-total'],50):
 b=get(f'{base}/api/read/json?num=50&start={start}');(R/f'raw/api-read-start-{start}.json').write_bytes(b);posts+=parse(b)['posts']
assert len(posts)==d['posts-total'] and len({p['id'] for p in posts})==len(posts)
(R/'posts.json').write_text(json.dumps({'tumblelog':d['tumblelog'],'posts-total':d['posts-total'],'posts':posts},ensure_ascii=False,indent=2))
try:(R/'raw/rss.xml').write_bytes(get(base+'/rss'))
except Exception as e:print('RSS unavailable',e)
print('Posts:',len(posts),'types:',Counter(p['type'] for p in posts),flush=True)
urls=set();avatar=f'https://api.tumblr.com/v2/blog/{name}.tumblr.com/avatar/512';urls.add(avatar)
for p in posts:
 for k,v in p.items():
  if isinstance(v,str):
   if k.endswith('avatar_url_128'):urls.add(v)
   urls.update(html.unescape(u) for u in re.findall(r'<img[^>]+src=[\"\x27]([^\"\x27]+)',v))
  if k=='photo-url-1280':urls.add(v)
 for ph in p.get('photos',[]):
  if ph.get('photo-url-1280'):urls.add(ph['photo-url-1280'])
errors=[];mapping={}
def download(u):
 try:
  b=get(u);ext=Image.open(io.BytesIO(b)).format.lower();ext={'jpeg':'jpg'}.get(ext,ext);rel='media/'+hashlib.sha256(u.encode()).hexdigest()[:18]+'.'+ext;(R/rel).write_bytes(b);return u,rel
 except Exception as e:errors.append({'url':u,'error':str(e)});return u,None
with ThreadPoolExecutor(max_workers=12) as pool:
 for u,f in pool.map(download,urls):
  if f:mapping[u]=f
print('Media:',len(mapping),'failed:',len(errors),flush=True)
(R/'media-map.json').write_text(json.dumps(mapping,indent=2));(R/'media-errors.json').write_text(json.dumps(errors,indent=2))
def esc(x):return html.escape(str(x),quote=True)
def local(s):
 def sub(m):
  u=html.unescape(m[2]);return 'src='+m[1]+mapping.get(u,m[2])+m[1]+(' data-original-src="'+esc(u)+'"' if u in mapping else '')
 return re.sub(r'src=([\"\x27])(.*?)\1',sub,s)
def body(p):
 t=p['type']
 if t=='regular':return ('<h2>'+p.get('regular-title','')+'</h2>' if p.get('regular-title') else '')+p.get('regular-body','')
 if t=='answer':return '<div class="qbox">'+p.get('question','')+'</div>'+p.get('answer','')
 if t=='photo':
  photos=p.get('photos') or [p];return ''.join('<img src="'+esc(ph.get('photo-url-1280',ph.get('photo-url-500','')))+'">' for ph in photos)+p.get('photo-caption','')
 if t=='quote':return '<blockquote>'+p.get('quote-text','')+'</blockquote>'+p.get('quote-source','')
 if t=='link':return '<p><a href="'+esc(p.get('link-url',''))+'">'+p.get('link-text','')+'</a></p>'+p.get('link-description','')
 if t=='conversation':return '<h2>'+p.get('conversation-title','')+'</h2>'+''.join('<p>'+esc(x.get('phrase',''))+'</p>' for x in p.get('conversation',[]))
 if t=='video':return p.get('video-player','')+p.get('video-caption','')
 if t=='audio':return p.get('audio-player','')+p.get('audio-caption','')
 return '<pre>'+esc(json.dumps(p,ensure_ascii=False,indent=2))+'</pre>'
old=Path('template.html').read_text();head=old[:old.index('</head>')].replace('Fawn Of Faith (@butdaddyilovehim11)',esc(d['tumblelog']['title'])+' (@'+name+')')+'</head><body>'
nav=old[old.index('<div class="topnav">'):old.index('<div class="wrap">')];nav=re.sub(r'src="media/blog-avatar-512.png"','src="'+mapping.get(avatar,avatar)+'"',nav)
aimg='<img class="blog-avatar" src="'+esc(mapping.get(avatar,avatar))+'" alt="Blog avatar">'
parts=[head,nav,'<div class="wrap"><div class="blogcard"><div class="row">',aimg,'<div><h1>'+esc(d['tumblelog']['title'])+'</h1><div class="handle">@'+name+'</div><div class="desc">'+d['tumblelog']['description']+'</div><div class="stats">'+str(len(posts))+' posts</div><div class="actions"><span class="btn-follow">Follow</span><a class="btn-ghost" href="https://www.tumblr.com/'+name+'">View on Tumblr</a><a class="btn-ghost" href="#archive">Archive</a></div><div class="archivenote">Offline archive · refreshed automatically · Tumblr-style presentation, not a pixel-for-pixel copy. Original source responses preserved in raw/. Controls are decorative.</div></div></div></div><div class="archivecard" id="archive"><h2>Archive</h2><div class="sub">'+str(len(posts))+' posts · newest first</div><div class="list">']
for p in posts:
 text=html.unescape(re.sub('<[^>]*>',' ',body(p)));text=re.sub(r'\s+',' ',text).strip()
 parts.append('<div class="item"><span class="d">'+esc(p['date'][:16])+'</span><a href="#post-'+p['id']+'">'+esc(text[:100] or p['type'])+'</a></div>')
parts.append('</div></div>')
for p in posts:
 av=p.get('reblogged_from_avatar_url_128',avatar);src=p.get('reblogged-from-name');who='<b>'+name+'</b> '+('reblogged this from <a href="'+esc(p.get('reblogged-from-url',''))+'">'+esc(src)+'</a>' if src else 'posted this')
 parts.append('<article class="post" id="post-'+p['id']+'"><div class="post-head"><img class="av" src="'+esc(mapping.get(av,av))+'" alt=""><div class="who">'+who+'<div class="chain">'+esc(p['date'])+'</div></div></div><div class="post-body">'+local(body(p))+'</div>')
 parts.append('<div class="tags">'+' '.join('<span>#'+esc(t)+'</span>' for t in p.get('tags',[]))+'</div><div class="post-foot"><span class="notes">'+esc(p.get('note-count',0))+' notes</span><div class="actions" aria-label="Decorative post actions"><span>↗</span><span>⟳</span><span>♡</span></div></div><div class="permalink"><a href="'+esc(p['url'])+'">Original post</a></div></article>')
parts.append('<div class="pagefoot">Offline archive · @'+name+' · refreshed automatically</div></div></body></html>');h='\n'.join(parts);(R/'archive.html').write_text(h);(R/'index.html').write_text(h)
# Embed images, compressing only display avatars; originals remain untouched in media/.
for u,rel in mapping.items():
 b=(R/rel).read_bytes();im=Image.open(io.BytesIO(b));fmt=im.format;isav='avatar' in u
 if isav:
  im.thumbnail((96,96));out=io.BytesIO();im.save(out,format='PNG',optimize=True);b=out.getvalue();fmt='PNG'
 mime='image/'+{'JPG':'jpeg','JPEG':'jpeg'}.get(fmt,fmt.lower());data='data:'+mime+';base64,'+base64.b64encode(b).decode();h=h.replace('src="'+rel+'"','src="'+data+'"')
(R/'archive-embedded.html').write_text(h)
with (R/'posts.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['id','type','date','url','reblog source','tags']);w.writerows([p['id'],p['type'],p['date'],p['url'],p.get('reblogged-from-url',''),json.dumps(p.get('tags',[]),ensure_ascii=False)] for p in posts)
(R/'MANIFEST.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(R))+'\n' for p in sorted((R/'raw').iterdir())))
(R/'README.txt').write_text(f'''{d['tumblelog']['title']} (@{name}) — offline archive
Source: https://www.tumblr.com/{name}
Captured: {TODAY}
{len(posts)} of {d['posts-total']} reported posts archived.
Open archive.html with media/ alongside it, or archive-embedded.html alone.
Same dark navy Tumblr-style presentation as the prior archive; not a pixel-perfect reproduction of the original site. Navigation and action controls are decorative, except links.
Post HTML and metadata are taken from the public Tumblr API without editorial changes. Offline image src attributes are localized; original URLs remain in posts.json and data-original-src attributes. Original media bytes are preserved in media/. Embedded preview avatars are resized for performance.
raw/ contains original API responses and RSS. MANIFEST.sha256 records their checksums. posts.json preserves all returned post fields; posts.csv is an index.
Media downloads: {len(mapping)} successful; {len(errors)} failed (see media-errors.json).
Externally hosted video/audio embeds and outbound links may require internet and may not display in the in-app preview. This is a snapshot of publicly returned posts, not deleted/private posts or a complete notes/comment history.
''')
with zipfile.ZipFile(str(R.parent/(name+'-archive.zip')),'w',zipfile.ZIP_DEFLATED) as z:
 for p in R.rglob('*'):
  if p.is_file():z.write(p,Path(name)/p.relative_to(R))
print('DONE',len(posts),'articles',len(mapping),'media',flush=True)
