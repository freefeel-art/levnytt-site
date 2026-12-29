#!/usr/bin/env python3
"""Local NotebookLM image intake in the existing LevNytt bank. Never publishes.
Run through production_guard.mjs media-run, then existing business operator reviews.
Unknown inputs are held, content hashes identify revisions, originals are immutable.
"""
from __future__ import annotations
import argparse, contextlib, fcntl, hashlib, io, json, os, re, shutil, subprocess, tempfile, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath
from PIL import Image, ImageOps, ImageDraw
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

SITE=Path('/home/Yampales/levnytt-site')
ROOT=Path('/home/Yampales/profitandprivilege-media/levnytt/notebook-products')
INBOX=Path('/home/Yampales/Hämtningar/Notebook')
NS={'p':'http://schemas.openxmlformats.org/presentationml/2006/main','a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','pr':'http://schemas.openxmlformats.org/package/2006/relationships'}
VERSION='1'

def blocking_content_issues(issues):
 """Owner policy: an intentionally omitted pack is allowed; wrong packs/facts block.
 This classifies an actual human review, never grants channel/publication approval.
 """
 return [issue for issue in issues if issue.get('code') != 'PACK_MISSING']

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,data):
 p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
 text=json.dumps(data,ensure_ascii=False,indent=2)+'\n'
 if p.exists() and p.read_text()==text:return
 temp=p.with_name(p.name+'.tmp');temp.write_text(text);os.replace(temp,p)
def copy_checked(src,dst):
 dst.parent.mkdir(parents=True,exist_ok=True)
 if dst.exists():
  if sha(src)!=sha(dst):raise RuntimeError('IMMUTABLE_SOURCE_CONFLICT '+str(dst))
 else:shutil.copyfile(src,dst)
 assert sha(src)==sha(dst)
def record(p,root):
 d={'file':str(p.relative_to(root)),'sha256':sha(p),'bytes':p.stat().st_size}
 if p.suffix.lower() in ('.png','.jpg','.webp'):
  with Image.open(p) as im:im.verify()
  with Image.open(p) as im:d['width'],d['height']=im.size
 return d

def slides(src,out):
 """Fast path only if every slide is exactly one uncropped full-canvas bitmap.
 Otherwise LibreOffice renders the real slide, including overlays and text.
 """
 out.mkdir(exist_ok=True,parents=True)
 with zipfile.ZipFile(src) as z:
  presentation=ET.fromstring(z.read('ppt/presentation.xml'))
  size=presentation.find('p:sldSz',NS);cx,cy=int(size.attrib['cx']),int(size.attrib['cy'])
  rels=ET.fromstring(z.read('ppt/_rels/presentation.xml.rels'))
  targets={r.attrib['Id']:r.attrib['Target'] for r in rels}
  paths=[]
  for item in presentation.find('p:sldIdLst',NS):
   target=targets[item.attrib['{'+NS['r']+'}id']]
   paths.append(str(PurePosixPath('ppt')/target) if not target.startswith('/') else target.lstrip('/'))
  extracted=[]
  for i,name in enumerate(paths,1):
   slide=ET.fromstring(z.read(name)); tree=slide.find('p:cSld/p:spTree',NS)
   pics=tree.findall('p:pic',NS); meaningful=[e for e in tree if e.tag.rsplit('}',1)[-1] not in ('nvGrpSpPr','grpSpPr')]
   if len(pics)!=1 or len(meaningful)!=1 or slide.find('.//a:t',NS) is not None or slide.find('.//a:srcRect',NS) is not None or slide.find('.//a:effectLst',NS) is not None:break
   pic=pics[0]; x=pic.find('p:spPr/a:xfrm',NS)
   if x is None or x.attrib or x.find('a:off',NS).attrib!={'x':'0','y':'0'} or x.find('a:ext',NS).attrib!={'cx':str(cx),'cy':str(cy)}:break
   relname=str(PurePosixPath(name).parent/'_rels'/(PurePosixPath(name).name+'.rels'))
   relmap={r.attrib['Id']:r.attrib['Target'] for r in ET.fromstring(z.read(relname))}
   rid=pic.find('p:blipFill/a:blip',NS).attrib['{'+NS['r']+'}embed']
   media=os.path.normpath(str(PurePosixPath(name).parent/relmap[rid]))
   data=z.read(media);im=Image.open(io.BytesIO(data))
   if abs(im.width/im.height-cx/cy)>.001:break
   extracted.append((data,im.copy()))
  if len(extracted)==len(paths):
   files=[]
   for i,(data,im) in enumerate(extracted,1):
    p=out/f'slide-{i:02}.png'
    if data.startswith(b'\x89PNG'):p.write_bytes(data)
    else:im.save(p)
    files.append(p)
   pdf=out.parent/'deck.pdf';c=canvas.Canvas(str(pdf),pagesize=(cx/12700,cy/12700),invariant=1,pageCompression=1)
   for p in files:c.drawImage(ImageReader(str(p)),0,0,width=cx/12700,height=cy/12700);c.showPage()
   c.save();return files,'lossless-full-canvas-extraction',pdf
 # More complex future decks: bounded renderer, isolated LO profile.
 with tempfile.TemporaryDirectory(prefix='levnytt-lo-') as tmp:
  subprocess.run(['libreoffice','-env:UserInstallation=file://'+tmp+'/profile','--headless','--convert-to','pdf','--outdir',tmp,str(src)],check=True,timeout=180,capture_output=True)
  pdf=out.parent/'deck.pdf';shutil.copyfile(Path(tmp)/(src.stem+'.pdf'),pdf)
  subprocess.run(['pdftoppm','-scale-to','2560','-png',str(pdf),str(out/'slide')],check=True,timeout=180,capture_output=True)
 return sorted(out.glob('slide-*.png')),'libreoffice-pdf-render',pdf

def comic(src,out):
 out.mkdir(exist_ok=True,parents=True); reader=PdfReader(src);files=[]
 # NotebookLM comics in this batch have one full-page image per page.
 for i,page in enumerate(reader.pages,1):
  images=list(page.images)
  ops=page.get_contents().operations
  allowed={b'q',b'Q',b'cm',b'Do'}
  if len(images)==1 and all(op in allowed for _,op in ops):
   im=Image.open(io.BytesIO(images[0].data)); p=out/f'page-{i:02}.png';im.save(p);files.append(p)
  else:
   p=out/f'page-{i:02}.png'
   subprocess.run(['pdftoppm','-f',str(i),'-l',str(i),'-singlefile','-scale-to','3000','-png',str(src),str(p.with_suffix(''))],check=True,timeout=90,capture_output=True);files.append(p)
 return files

def variants(images,package,kind):
 result={}
 for channel in ('facebook','instagram','pinterest','website'):
  paths=[]
  for i,src in enumerate(images,1):
   im=Image.open(src).convert('RGB')
   if channel=='instagram':
    # Common square canvas; entire source is retained, no text/panel cuts.
    im=ImageOps.pad(im,(1080,1080),method=Image.Resampling.LANCZOS,color='white')
   elif channel=='pinterest':im.thumbnail((1500,3000),Image.Resampling.LANCZOS)
   elif channel=='facebook':im.thumbnail((2048,3000),Image.Resampling.LANCZOS)
   else:im.thumbnail((1530,2720),Image.Resampling.LANCZOS)
   ext='webp' if channel=='website' else 'jpg';p=package/channel/f'{kind}-{i:02}.{ext}';p.parent.mkdir(exist_ok=True,parents=True)
   im.save(p,quality=92 if channel!='website' else 88,**({'optimize':True,'subsampling':0} if ext=='jpg' else {'method':6}))
   paths.append(str(p.relative_to(package)))
   if channel=='website':
    small=im.copy();small.thumbnail((768,1366),Image.Resampling.LANCZOS);small.save(p.with_name(p.stem+'-768.webp'),quality=88,method=6)
  result[channel]=paths
 return result

def contact(images,p):
 thumbs=[]
 with Image.open(images[0]) as first:tile_height=430 if first.width>first.height else 900
 for i,src in enumerate(images,1):
  im=Image.open(src).convert('RGB');im.thumbnail((672,tile_height-45));tile=Image.new('RGB',(700,tile_height),'#dddddd');tile.paste(im,((700-im.width)//2,30));ImageDraw.Draw(tile).text((12,8),f'{i:02} {src.name}',fill='black');thumbs.append(tile)
 sheet=Image.new('RGB',(1400,tile_height*((len(thumbs)+1)//2)),'white')
 for i,t in enumerate(thumbs):sheet.paste(t,((i%2)*700,(i//2)*tile_height))
 sheet.save(p,quality=90)

def run(args):
 config=json.loads(args.config.read_text()); ROOT.mkdir(exist_ok=True,parents=True)
 with open(ROOT/'.production.operation-lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  known=set();packages=[];missing=[];discovered=[]
  for product in config['products']:
   for kind,name in product['files'].items():
    known.add(name);src=args.inbox/name
    if not src.is_file():
     missing.append({'productId':product['id'],'kind':kind,'file':str(src)});continue
    digest=sha(src);p=ROOT/(product['id']+'-'+product['slug'])/kind/digest
    manifest=p/'manifest.json'
    discovered.append({'productId':product['id'],'kind':kind,'source':str(src),'sha256':digest,'manifest':str(manifest),'state':'processed' if manifest.exists() else 'pending_processing'})
    if args.scan_only:continue
    if manifest.exists():
     m=json.loads(manifest.read_text())
     if m.get('processorVersion')!=VERSION:raise RuntimeError('Processor revision requires explicit reconciliation')
     assert m['source']['sha256']==digest
     for f in m['files']:assert sha(p/f['file'])==f['sha256'],str(p/f['file'])
     packages.append(str(manifest));continue
    p.mkdir(exist_ok=True,parents=True); original=p/'Originals'/f'{product["id"]}-{product["slug"]}-{kind}{src.suffix.lower()}';copy_checked(src,original)
    final=p/'Final';final.mkdir(exist_ok=True)
    if kind=='deck':images,method,pdf=slides(original,final/'slides')
    elif kind=='comic':images=comic(original,final/'pages');method='pdf-page-image-extraction-or-render'
    else:images=[original];method='original-png'
    channel_files=variants(images,p,kind);qa=p/'QA';qa.mkdir(exist_ok=True)
    contact(images,qa/'contact-sheet.jpg')
    # Device-size proof; publication approval is a separate human review.
    for i,img in enumerate(images,1):
     im=Image.open(img).convert('RGB');im.thumbnail((390,900),Image.Resampling.LANCZOS);im.save(qa/f'mobile-{i:02}.png')
    files=[record(f,p) for f in sorted(p.rglob('*')) if f.is_file()]
    m={'schemaVersion':1,'processorVersion':VERSION,'key':f'nlm-product-{product["id"]}-{kind}-{digest[:12]}','productId':product['id'],'productName':product['name'],'productSlug':product['slug'],'kind':kind,'contentOrigin':'notebooklm','source':{'inboxFile':str(src),'archivedFile':str(original.relative_to(p)),'sha256':digest,'bytes':src.stat().st_size},'method':method,'sourceImageCount':len(images),'channelFiles':channel_files,'destination':'https://levnytt.se/'+product['page'],'qaState':'pending_content_packaging_mobile_review','publicationAllowed':False,'schedulingAllowed':False,'published':False,'scheduled':False,'postIds':[],'files':files}
    save(manifest,m);packages.append(str(manifest))
    print(product['id'],kind,len(images),str(p),flush=True)
  unregistered=[{'file':str(f),'sha256':sha(f),'state':'hold_unmapped_product'} for f in sorted(args.inbox.iterdir()) if f.is_file() and f.suffix.lower() in ('.pptx','.png','.pdf') and f.name not in known]
  if args.scan_only:
   save(ROOT/'intake-discovery.json',{'inputs':discovered,'unmappedInputs':unregistered,'missingInputs':missing});print(json.dumps(discovered,ensure_ascii=False));return
  save(ROOT/'intake-manifest.json',{'schemaVersion':1,'inbox':str(args.inbox),'packages':packages,'unmappedInputs':unregistered,'missingInputs':missing,'newTimers':0,'externalWrites':0})
  print('Verified packages:',len(packages),'Unmapped:',len(unregistered))

if __name__=='__main__':
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--inbox',type=Path,default=INBOX);ap.add_argument('--config',type=Path,default=SITE/'config/notebook-products.json');ap.add_argument('--scan-only',action='store_true',help='Hash/discover only for the existing daily operator; no rendering');args=ap.parse_args();run(args)
