"""Browser test using a local proxy simulation via Playwright interception, not physical fnOS."""
from playwright.sync_api import sync_playwright
import urllib.request,urllib.error,tempfile,subprocess,pathlib,time,json
root=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as d:
 p=subprocess.Popen(['node',str(root/'app/server/server.js'),'--dev-user','browser-test','--data-dir',d,'--port','18101'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  time.sleep(.4)
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox','--disable-dev-shm-usage']); page=browser.new_page(viewport={'width':1100,'height':720}); errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
   def route(r):
    from urllib.parse import urlsplit
    u=urlsplit(r.request.url); url='http://127.0.0.1:18101'+u.path+('?' +u.query if u.query else '')
    headers={**r.request.headers,'Host':'127.0.0.1:18101','Origin':'https://nas.example:5667','Sec-Fetch-Site':'cross-site'}
    headers.pop('content-length',None); headers.pop('accept-encoding',None)
    q=urllib.request.Request(url,data=r.request.post_data_buffer,method=r.request.method,headers=headers)
    try: f=urllib.request.urlopen(q,timeout=5)
    except urllib.error.HTTPError as e: f=e
    r.fulfill(status=f.status,headers={k:v for k,v in f.headers.items() if k.lower() not in ['content-length','connection','transfer-encoding']},body=f.read())
   page.route('https://nas.example/**',route)
   page.goto('https://nas.example/app/feilefinance/'); page.locator('[data-go=entry]').click(); page.locator('#entryform').wait_for()
   assert page.locator('.entrypage').bounding_box()['width']<=541
   assert page.locator('.catgrid').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length')==5
   page.get_by_role('button',name='静电膜').click();page.locator('[name=amount]').fill('64.80');page.locator('[name=quantity]').fill('5000');assert '0.01296' in page.locator('#price').inner_text()
   page.screenshot(path='/mnt/data/feile-v102-entry-preview.png');page.locator('#entryform button[type=submit]').click();page.locator('.home').wait_for(); assert '64.80' in page.locator('.home').inner_text();print('PASS browser compact entry, price preview and saved purchase')
   page.locator('[data-go=settings]').click();page.locator('[data-go=categories]').click();
   g=page.locator('.group').filter(has_text='手表货款');g.locator('[data-addcat]').click();page.locator('#catform input[name=name]').fill('歌迪');page.screenshot(path='/mnt/data/feile-v102-category-preview.png');page.locator('#catform button.primary').click();page.get_by_text('歌迪',exact=True).wait_for();assert not page.locator('#modal').is_visible();print('PASS browser add supplier category and modal closure with proxy headers')
   assert not errors,errors
   browser.close()
 finally:p.terminate();p.wait(timeout=5)
