from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from urllib.request import Request, urlopen
import os, json, base64, hmac, tempfile
ROOT=Path(__file__).resolve().parent
AD_FILE=Path(os.getenv("AD_FILE", str(ROOT/"data"/"banner.json")))
ADMIN_USER=os.getenv("ADMIN_USER", "owner")
ADMIN_PASSWORD=os.getenv("ADMIN_PASSWORD", "")
SUPABASE_URL=os.getenv('SUPABASE_URL','').rstrip('/')
SUPABASE_SECRET_KEY=os.getenv('SUPABASE_SECRET_KEY','')
def supabase_banner(write=False,payload=None):
 if not SUPABASE_SECRET_KEY:raise OSError('Supabase secret key is not configured')
 path='/rest/v1/wifi_banner?on_conflict=id' if write else '/rest/v1/wifi_banner?id=eq.1&select=payload'
 headers={'apikey':SUPABASE_SECRET_KEY,'Content-Type':'application/json'}
 if not SUPABASE_SECRET_KEY.startswith('sb_secret_'):headers['Authorization']='Bearer '+SUPABASE_SECRET_KEY
 if write:headers['Prefer']='resolution=merge-duplicates,return=minimal'
 data=json.dumps({'id':1,'payload':payload}).encode() if write else None
 with urlopen(Request(SUPABASE_URL+path,data=data,headers=headers),timeout=8) as res:
  if not write:
   rows=json.load(res);return rows[0]['payload'] if rows else None
PUBLIC_URL=os.getenv("PUBLIC_URL", "").rstrip("/")
blob=os.urandom(512*1024)
class H(BaseHTTPRequestHandler):
 def reply(self,data,kind="application/octet-stream",status=200):
  self.send_response(status);self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Type",kind);self.send_header('Cache-Control','no-store, no-transform');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def auth(self):
  if not ADMIN_PASSWORD:
   self.send_error(404);return False
  if not PUBLIC_URL.startswith('https://') and self.client_address[0] not in ('127.0.0.1','::1'):
   self.send_error(403);return False
  expected='Basic '+base64.b64encode(f'{ADMIN_USER}:{ADMIN_PASSWORD}'.encode()).decode()
  if hmac.compare_digest(self.headers.get('Authorization','').encode(),expected.encode()):return True
  self.send_response(401);self.send_header('WWW-Authenticate','Basic realm="Private WiFi Admin", charset="UTF-8"');self.send_header('Cache-Control','no-store');self.send_header('X-Robots-Tag','noindex, nofollow');self.end_headers();return False
 def ad(self):
  if SUPABASE_URL:return supabase_banner()
  try:return json.loads(AD_FILE.read_text())
  except FileNotFoundError:return None
 def save_ad(self):
  if not self.auth():return
  # A cross-site HTML form cannot send this custom header; no CORS is enabled.
  origin=self.headers.get('Origin')
  allowed=PUBLIC_URL or f'http://localhost:{os.getenv("PORT","8000")}'
  if self.headers.get('X-Admin-Action')!='banner' or origin!=allowed or self.headers.get_content_type()!='application/json':return self.reply(b'Invalid admin request. Use the configured website URL.','text/plain',403)
  try:
   n=int(self.headers.get('Content-Length','0'))
   if not 0<n<=1450000:raise ValueError()
   a=json.loads(self.rfile.read(n))
   if a is not None:
    if not isinstance(a,dict):raise ValueError()
    link=a['link'];u=urlsplit(link)
    if len(link)>2048 or u.scheme!='https' or not u.hostname or u.username or u.password or any(ord(c)<=32 for c in link) or a['placement'] not in ('wifi','dns'):raise ValueError()
    image=base64.b64decode(a['image'],validate=True)
    if not 0<len(image)<=1048576:raise ValueError()
    mime=('image/png' if image.startswith(b'\x89PNG\r\n\x1a\n') else 'image/jpeg' if image.startswith(b'\xff\xd8\xff') else 'image/webp' if image[:4]==b'RIFF' and image[8:12]==b'WEBP' else '')
    if not mime:raise ValueError()
    a=dict(link=link,placement=a['placement'],image=a['image'],mime=mime)
  except (ValueError,KeyError,TypeError,AttributeError):return self.reply(b'Use an HTTPS link and a PNG, JPG or WebP image up to 1 MiB.','text/plain',400)
  try:
   if SUPABASE_URL:
    supabase_banner(True,a)
    return self.reply(b'ok','text/plain')
   AD_FILE.parent.mkdir(parents=True,exist_ok=True)
   with tempfile.NamedTemporaryFile(mode='w',dir=AD_FILE.parent,delete=False) as f:json.dump(a,f)
   try:os.replace(f.name,AD_FILE)
   finally:Path(f.name).unlink(missing_ok=True)
  except OSError:return self.reply(b'Banner storage is unavailable.','text/plain',503)
  self.reply(b'ok','text/plain')
 def route(self):
  url=urlsplit(self.path)
  if url.path in ('/api/index','/api/index.py'):
   return '/'+parse_qs(url.query).get('_route',[''])[0].lstrip('/')
  return url.path
 def do_GET(self):
  p=self.route()
  if p=='/admin':
   if self.auth():self.reply((ROOT/'admin.html').read_bytes(),'text/html; charset=utf-8')
  elif p=='/robots.txt':
   rules='User-agent: *\nDisallow: /admin\n'
   if PUBLIC_URL:rules+=f'Sitemap: {PUBLIC_URL}/sitemap.xml\n'
   self.reply(rules.encode(),'text/plain; charset=utf-8')
  elif p=='/sitemap.xml' and PUBLIC_URL:
   from xml.sax.saxutils import escape
   self.reply(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>{escape(PUBLIC_URL)}/</loc></url></urlset>'.encode(),'application/xml')
  elif p in ('/api/ad','/ad-image'):
   try:a=self.ad()
   except (OSError,ValueError):return self.send_error(503)
   if p=='/api/ad':self.reply(json.dumps({k:a[k] for k in ('link','placement')} if a else None).encode(),'application/json')
   elif a:self.reply(base64.b64decode(a['image']),a['mime'])
   else:self.send_error(404)
  elif p=='/ping':self.reply(b'ok')
  elif p=='/download':self.reply(blob)
  elif p=='/network-info':self.reply(json.dumps({'peer':self.client_address[0]}).encode(),'application/json')
  elif p in ('/','/index.html'):self.reply(Path(__file__).with_name('index.html').read_bytes(),'text/html; charset=utf-8')
  else:self.send_error(404)
 def do_POST(self):
  if self.route()=='/admin/banner':return self.save_ad()
  if self.route()!='/upload':return self.send_error(404)
  try:n=int(self.headers.get('Content-Length',''))
  except ValueError:return self.send_error(400)
  if not 0<n<=len(blob):return self.send_error(413)
  if len(self.rfile.read(n))!=n:return self.send_error(400)
  self.reply(b'ok')
if __name__=='__main__':
 ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),H).serve_forever()
