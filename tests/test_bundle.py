"""Pre-deploy smoke test against the actual bundled site. No data-gate bypass."""
from pathlib import Path
import sys, subprocess, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright
p=Path(sys.argv[1]).resolve();html=p.read_text(encoding='utf-8')
soup=BeautifulSoup(html,'html.parser')
bundle=soup.find('script',id='pbl-data-bundle');assert bundle and bundle.get_text().strip()!='null','bundle missing'
for script in soup.find_all('script'):
 if script.get('src') or script.get('type')=='application/json':continue
 with tempfile.NamedTemporaryFile(suffix='.js',mode='w') as f:
  f.write(script.get_text());f.flush();subprocess.run(['node','--check',f.name],check=True)
with sync_playwright() as pw:
 opts={'headless':True,'args':['--no-sandbox']}
 if Path('/usr/bin/chromium').exists():opts['executable_path']='/usr/bin/chromium'
 browser=pw.chromium.launch(**opts)
 context=browser.new_context(viewport={'width':844,'height':390},is_mobile=True,has_touch=True)
 context.route('https://**/*',lambda route:route.abort())
 page=context.new_page();errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
 # Use a loopback origin for real browser storage without external network access.
 class Handler(BaseHTTPRequestHandler):
  def do_GET(self):
   if self.path!='/': self.send_error(404);return
   body=html.encode('utf-8');self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
 threading.Thread(target=server.serve_forever,daemon=True).start()
 page.goto('http://127.0.0.1:'+str(server.server_port)+'/',wait_until='domcontentloaded')
 page.wait_for_function("typeof dexLoaded!=='undefined' && dexLoaded && !document.querySelector('main').inert",timeout=60000)
 result=page.evaluate('''()=>{let n=speciesGroups().size;let bad=Object.values(D).filter(d=>!d.transformOnly).filter(d=>{let c=sample(d.id);return !roadEngine.validConfig(c)||!roadEngine.compatible({key:c.itemKey},d,c.moves)});soloStart();tab('battle');return {species:n,bad:bad.slice(0,10).map(d=>d.n),sides:sides.map(x=>x.length),moves:$('moves').children.length,shiny:rollShiny122(()=>0)&&!rollShiny122(()=>255)}}''')
 assert result['species']==1025,result
 assert not result['bad'] and result['sides']==[6,6] and result['moves']>0 and result['shiny'],result
 assert page.evaluate("async()=>{let old=turn;await soloPlay({kind:'move',id:allowed(A(0))[0]});return turn>old||ended||forced}"),'turn failed'
 assert not errors,errors
 print('Production bundle smoke PASS',result)
 browser.close();server.shutdown();server.server_close()
