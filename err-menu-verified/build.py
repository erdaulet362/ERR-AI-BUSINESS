import concurrent.futures as cf, urllib.request as u, urllib.parse as p, json, re, os, html
from html.parser import HTMLParser
ITEMS=json.loads("[[\"Frost Bakery\",\"Кондитерлік\",\"https://templatemo.com/tm-613-frost-bakery\"],[\"Klassy Cafe\",\"Ресторан\",\"https://templatemo.com/tm-558-klassy-cafe\"],[\"Simple House\",\"Ресторан\",\"https://templatemo.com/tm-539-simple-house\"],[\"Eatery\",\"Ресторан\",\"https://templatemo.com/tm-515-eatery\"],[\"Victory\",\"Ресторан\",\"https://templatemo.com/tm-507-victory\"],[\"Cafe House\",\"Кофейня\",\"https://templatemo.com/tm-466-cafe-house\"],[\"Pizza\",\"Пицца\",\"https://templatemo.com/tm-459-pizza\"],[\"Grill\",\"Ресторан\",\"https://templatemo.com/tm-417-grill\"],[\"Restoran\",\"Ресторан\",\"https://htmlcodex.com/bootstrap-restaurant-template/\"],[\"BD Restaurant\",\"Ресторан\",\"https://htmlcodex.com/bd-restaurant-html-restaurant-template/\"],[\"Baker\",\"Кондитерлік\",\"https://htmlcodex.com/bakery-website-template/\"],[\"Burger King\",\"Фастфуд\",\"https://htmlcodex.com/food-website-template/\"],[\"KOPPEE\",\"Кофейня\",\"https://htmlcodex.com/coffee-shop-html-template/\"],[\"Italian Cuisine\",\"Ресторан\",\"https://htmlcodex.com/free-restaurant-templates/\"],[\"CakeZone\",\"Кондитерлік\",\"https://htmlcodex.com/cake-shop-website-template/\"],[\"CHEFER\",\"Ресторан\",\"https://htmlcodex.com/chef-website-template/\"]]")
ITEMS += json.loads("[[\"iCREAM\",\"Кондитерлік\",\"https://htmlcodex.com/ice-cream-shop-website-template/\"],[\"Pizza (Colorlib)\",\"Пицца\",\"https://colorlib.com/wp/template/pizza/\"],[\"Bakery (Colorlib)\",\"Кондитерлік\",\"https://colorlib.com/wp/template/bakery/\"],[\"Foodfun (Colorlib)\",\"Фастфуд\",\"https://colorlib.com/wp/template/foodfun/\"],[\"Bakery2 (Colorlib)\",\"Кондитерлік\",\"https://colorlib.com/wp/template/bakery2/\"],[\"Restaurant (Colorlib)\",\"Ресторан\",\"https://colorlib.com/wp/template/restaurant/\"],[\"Diner (Colorlib)\",\"Ресторан\",\"https://colorlib.com/wp/template/diner/\"],[\"Tasteit (Colorlib)\",\"Ресторан\",\"https://colorlib.com/wp/template/tasteit/\"],[\"Sneaky (Colorlib)\",\"Ресторан\",\"https://colorlib.com/wp/template/sneaky/\"],[\"TheVenue (Colorlib)\",\"Ресторан\",\"https://colorlib.com/wp/template/thevenue/\"],[\"Cake (Colorlib)\",\"Кондитерлік\",\"https://colorlib.com/wp/template/cake/\"],[\"Appetizer (Colorlib)\",\"Ресторан\",\"https://colorlib.com/wp/template/appetizer/\"],[\"SpiceHaven\",\"Ресторан\",\"https://themewagon.com/themes/spicehaven/\"],[\"Chef’sKitchen\",\"Ресторан\",\"https://themewagon.com/themes/chefskitchen/\"],[\"FoodwaGon\",\"Фастфуд\",\"https://themewagon.com/themes/free-bootstrap-5-html5-restaurant-food-website-template-foodwagon/\"],[\"Risotto\",\"Ресторан\",\"https://themewagon.com/themes/free-html5-restaurant-website-template-one-page/\"],[\"Meal\",\"Ресторан\",\"https://themewagon.com/themes/free-html5-responsive-restaurant-template/\"],[\"Coffee\",\"Кофейня\",\"https://themewagon.com/themes/free-coffee-shop-bootstrap-template-coffee/\"],[\"Food Funday\",\"Ресторан\",\"https://themewagon.com/themes/free-bootstrap-restaurant-template-food-funday/\"],[\"Delfood\",\"Фастфуд\",\"https://themewagon.com/themes/delfood-free-responsive-bootstrap-4-restaurant-website-template/\"],[\"Touche\",\"Ресторан\",\"https://themewagon.com/themes/bootstrap-free-html-restaurant-website-template-touche/\"],[\"Mamma’s Kitchen\",\"Ресторан\",\"https://themewagon.com/themes/mammas-kitchen-free-responsive-html5-bootstrap-restaurant-template/\"],[\"Kusina\",\"Ресторан\",\"https://themewagon.com/themes/free-bootstrap-4-html5-restaurant-website-template-kusina/\"],[\"Yummy\",\"Ресторан\",\"https://bootstrapmade.com/yummy-bootstrap-restaurant-website-template/\"],[\"Restaurantly\",\"Ресторан\",\"https://bootstrapmade.com/restaurantly-restaurant-template/\"]]")
class Parser(HTMLParser):
 def __init__(self):
  super().__init__();self.img=[];self.meta=[];self.links=[];self.frames=[];self.styles=[];self.headings=0;self.link=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=='iframe':self.frames.append(a.get('src',''))
  if tag=='link' and 'stylesheet' in a.get('rel',''):self.styles.append(a.get('href',''))
  if tag in ('h1','h2','h3'):self.headings+=1
  if tag=='img': self.img.append((a.get('data-src') or a.get('src',''),a.get('alt','')))
  if tag=='meta' and a.get('property')=='og:image':self.meta.append(a.get('content',''))
  if tag=='a':self.link=[a.get('href',''),'']
 def handle_data(self,d):
  if self.link:self.link[1]+=d
 def handle_endtag(self,t):
  if t=='a' and self.link:self.links.append(self.link);self.link=None
def get(url,limit=3000000):
 if not url.startswith('https://'):raise ValueError('not HTTPS')
 with u.urlopen(u.Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; ERRMenuCatalog/1.0)','Accept':'*/*'}),timeout=12) as r:
  if r.status!=200:raise ValueError(r.status)
  return r.read(limit+1),r.headers.get('Content-Type',''),r.geturl()
def resolve_demo(url,depth=0):
 if depth>3:raise ValueError('nested wrappers')
 body,ct,final=get(url);page=Parser();page.feed(body.decode('utf-8','replace'))
 if 'html' not in ct.lower():raise ValueError('not HTML')
 # Follow the actual embedded demonstration, not the provider download/advertisement page.
 for frame in page.frames:
  if not frame or any(v in frame.lower() for v in ['youtube','google','maps','facebook','ads','doubleclick']):continue
  try:return resolve_demo(p.urljoin(final,frame),depth+1)
  except Exception:pass
 host=p.urlparse(final).hostname or ''
 path=p.urlparse(final).path.lower()
 if (host in ('htmlcodex.com','www.htmlcodex.com','themewagon.com','www.themewagon.com','bootstrapmade.com','www.bootstrapmade.com') and not path.startswith('/demo/')) or path.startswith('/live/') or path in ('/demo/','/preview/'):raise ValueError('provider wrapper')
 text=body.decode('utf-8','replace').lower()
 if page.headings<2 or len(page.img)<2 or not page.styles or '<title' not in text:raise ValueError('not a complete design')
 if 'your ad here' in text or '404 not found' in text or 'page not found' in text:raise ValueError('advertising/error page')
 # Check actual linked stylesheet and at least two images from the demo.
 css_ok=False
 for css in page.styles[:8]:
  try:
   c,typ,_=get(p.urljoin(final,css),2000000)
   if 'css' in typ.lower() and len(c)>100:css_ok=True;break
  except Exception:pass
 if not css_ok:raise ValueError('missing stylesheet')
 image_ok=0
 for src,alt in page.img[:12]:
  if not src:continue
  try:
   c,typ,_=get(p.urljoin(final,src),5000000)
   if typ.lower().startswith('image/') and len(c)>2000:image_ok+=1
  except Exception:pass
  if image_ok>=2:break
 if image_ok<2:raise ValueError('missing demo photos')
 return final
def verify(it):
 name,cat,source=it
 try:
  body,ct,final=get(source);parser=Parser();parser.feed(body.decode('utf-8','replace'))
  demo=None
  for href,label in parser.links:
   if (label.strip().lower() in ('live view','live preview','live demo','preview','demo') or ('preview' in label.strip().lower() and len(label.strip())<40)) and href:
    try:
     candidate=resolve_demo(p.urljoin(final,href))
     if 'themewagon.com' in source:
      host=p.urlparse(candidate).hostname or ''
      expected=re.sub(r'[^a-z0-9]','',name.lower())
      actual=re.sub(r'[^a-z0-9]','',p.urlparse(candidate).path.lower())
      if host!='preview.themewagon.com' or expected not in actual:raise ValueError('unrelated demo')
     demo=candidate;break
    except Exception as exc:print('DEMO SKIP',name,str(exc),flush=True)
  if not demo:raise ValueError('no working direct demo')
  candidates=[]
  if 'templatemo.com' in source:
   num=re.search(r'/tm-(\d+)',source).group(1)
   candidates += [p.urljoin(final,src) for src,alt in parser.img if num in src and ('screenshot' in src or num in alt)]
   candidates += [p.urljoin(final,href) for href,label in parser.links if 'full-size screenshot' in label.lower()]
  else:
   candidates += [p.urljoin(final,src) for src in parser.meta if src]
   candidates += [p.urljoin(final,src) for src,alt in parser.img if ('template' in alt.lower() or name.split(' (')[0].lower() in alt.lower()) and src and 'logo' not in src][:5]
  for image in dict.fromkeys(candidates):
   try:
    content,ctype,imgfinal=get(image,5000000)
    if not ctype.lower().startswith('image/') or len(content)<5000 or len(content)>5000000:continue
    print('PASS',name,demo,imgfinal,flush=True)
    return dict(name=name,cat=cat,source=source,demo=demo,img=imgfinal,author={'templatemo.com':'TemplateMo','htmlcodex.com':'HTML Codex','colorlib.com':'Colorlib','themewagon.com':'ThemeWagon','bootstrapmade.com':'BootstrapMade'}.get(p.urlparse(source).hostname,'Автор'))
   except Exception:pass
  raise ValueError('no verified author image')
 except Exception as exc:print('SKIP',name,str(exc),flush=True)
 return None
with cf.ThreadPoolExecutor(max_workers=8) as pool: data=[x for x in pool.map(verify,ITEMS) if x]
data=list({x['demo'].rstrip('/'):x for x in reversed(data)}.values())[::-1]
if len(data)<15:raise SystemExit('Fewer than 15 verified designs; preserving previous deployment')
for i,item in enumerate(data,1):item['id']=f'{i:02d}'
print('VERIFIED_COUNT='+str(len(data)),flush=True)
os.makedirs('public',exist_ok=True)
with open('catalog.html',encoding='utf-8') as f: page=f.read()
with open('public/index.html','w',encoding='utf-8') as f:f.write(page.replace('__VERIFIED_DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')))
with open('public/verified.json','w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False)

# Verify the actual published catalog script parses before publishing, when Node is present.
import shutil, subprocess
if shutil.which('node'):
 with open('public/index.html',encoding='utf-8') as f: published=f.read()
 js=published.split('<script>',1)[1].split('</script>',1)[0]
 with open('catalog-test.js','w',encoding='utf-8') as f:f.write(js)
 subprocess.run(['node','--check','catalog-test.js'],check=True)
 print('CATALOG_JS_SYNTAX=PASS',flush=True)
else:print('CATALOG_JS_SYNTAX=NODE_UNAVAILABLE',flush=True)
