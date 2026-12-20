import concurrent.futures as cf, urllib.request as u, urllib.parse as p, json, re, os, html
from html.parser import HTMLParser
ITEMS=json.loads("[[\"Frost Bakery\",\"Кондитерлік\",\"https://templatemo.com/tm-613-frost-bakery\"],[\"Klassy Cafe\",\"Ресторан\",\"https://templatemo.com/tm-558-klassy-cafe\"],[\"Simple House\",\"Ресторан\",\"https://templatemo.com/tm-539-simple-house\"],[\"Eatery\",\"Ресторан\",\"https://templatemo.com/tm-515-eatery\"],[\"Victory\",\"Ресторан\",\"https://templatemo.com/tm-507-victory\"],[\"Cafe House\",\"Кофейня\",\"https://templatemo.com/tm-466-cafe-house\"],[\"Pizza\",\"Пицца\",\"https://templatemo.com/tm-459-pizza\"],[\"Grill\",\"Ресторан\",\"https://templatemo.com/tm-417-grill\"],[\"Restoran\",\"Ресторан\",\"https://htmlcodex.com/bootstrap-restaurant-template/\"],[\"BD Restaurant\",\"Ресторан\",\"https://htmlcodex.com/bd-restaurant-html-restaurant-template/\"],[\"Baker\",\"Кондитерлік\",\"https://htmlcodex.com/bakery-website-template/\"],[\"Burger King\",\"Фастфуд\",\"https://htmlcodex.com/food-website-template/\"],[\"KOPPEE\",\"Кофейня\",\"https://htmlcodex.com/coffee-shop-html-template/\"],[\"Italian Cuisine\",\"Ресторан\",\"https://htmlcodex.com/free-restaurant-templates/\"],[\"CakeZone\",\"Кондитерлік\",\"https://htmlcodex.com/cake-shop-website-template/\"],[\"CHEFER\",\"Ресторан\",\"https://htmlcodex.com/chef-website-template/\"]]")
class Parser(HTMLParser):
 def __init__(self):
  super().__init__();self.img=[];self.meta=[];self.links=[];self.link=None
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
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
def verify(it):
 name,cat,source=it
 try:
  body,ct,final=get(source);parser=Parser();parser.feed(body.decode('utf-8','replace'))
  candidates=[]
  if 'templatemo.com' in source:
   num=re.search(r'/tm-(\d+)',source).group(1)
   candidates += [p.urljoin(final,src) for src,alt in parser.img if num in src and ('screenshot' in src or num in alt)]
   candidates += [p.urljoin(final,href) for href,label in parser.links if 'full-size screenshot' in label.lower()]
  else:
   candidates += [p.urljoin(final,src) for src in parser.meta if src]
   candidates += [p.urljoin(final,src) for src,alt in parser.img if 'template' in alt.lower() and src and 'logo' not in src][:3]
  for image in dict.fromkeys(candidates):
   try:
    content,ctype,imgfinal=get(image,5000000)
    if not ctype.lower().startswith('image/') or len(content)<5000 or len(content)>5000000:continue
    print('PASS',name,source,imgfinal,flush=True)
    return dict(name=name,cat=cat,source=source,img=imgfinal,author='TemplateMo' if 'templatemo.com' in source else 'HTML Codex')
   except Exception:pass
  print('SKIP',name,'no verified author image',flush=True)
 except Exception as exc:print('SKIP',name,str(exc),flush=True)
 return None
with cf.ThreadPoolExecutor(max_workers=8) as pool: data=[x for x in pool.map(verify,ITEMS) if x]
if not data:raise SystemExit('No verified design thumbnails; refusing empty publish')
print('VERIFIED_COUNT='+str(len(data)),flush=True)
os.makedirs('public',exist_ok=True)
with open('catalog.html',encoding='utf-8') as f: page=f.read()
with open('public/index.html','w',encoding='utf-8') as f:f.write(page.replace('__VERIFIED_DATA__',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')))
