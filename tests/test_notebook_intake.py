"""Preservation and repeat-run contracts, using real supplied media and isolated temp roots."""
import contextlib,io,json,sys,tempfile,unittest,zipfile,subprocess
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import levnytt_notebook as n

class IntakePreservation(unittest.TestCase):
 def test_repeated_input_revisions_unknowns_and_tampering(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);inbox=root/'inbox';inbox.mkdir();out=root/'bank';src=inbox/'known.png';Image.new('RGB',(90,160),'navy').save(src)
   config=root/'products.json';n.save(config,{'products':[{'id':'099','slug':'test-product','name':'Test Product','page':'existing-guide','files':{'infographic':'known.png'}}]})
   args=type('Args',(),{'config':config,'inbox':inbox,'scan_only':False})()
   with patch.object(n,'ROOT',out),contextlib.redirect_stdout(io.StringIO()):
    n.run(args);before={str(p.relative_to(out)):n.sha(p) for p in out.rglob('*') if p.is_file()};n.run(args);after={str(p.relative_to(out)):n.sha(p) for p in out.rglob('*') if p.is_file()};self.assertEqual(before,after)
    Image.new('RGB',(90,160),'green').save(src);n.run(args);self.assertEqual(len(list(out.glob('*/*/*/manifest.json'))),2)
    for rel,digest in before.items():
     if rel!='intake-manifest.json':self.assertEqual(n.sha(out/rel),digest)
    Image.new('RGB',(20,20),'red').save(inbox/'unmapped.png');n.run(args);index=json.loads((out/'intake-manifest.json').read_text());self.assertEqual(index['unmappedInputs'][0]['state'],'hold_unmapped_product')
    current=next(p for p in out.glob('*/*/*/manifest.json') if json.loads(p.read_text())['source']['sha256']==n.sha(src));m=json.loads(current.read_text());derivative=current.parent/m['channelFiles']['facebook'][0];derivative.write_bytes(b'changed')
    with self.assertRaises(AssertionError):n.run(args)
 def test_real_deck_lossless_order_and_pdf_pixels(self):
  src=n.INBOX/'NeoLife_All-C_och_C-vitamin_i_vardagen_(2).pptx'
  if not src.exists():self.skipTest('Original supplied deck is not available on this machine')
  with tempfile.TemporaryDirectory() as td:
   images,method,pdf=n.slides(src,Path(td)/'slides');self.assertEqual(method,'lossless-full-canvas-extraction');self.assertEqual(len(images),10)
   with zipfile.ZipFile(src) as z:
    for i,img in enumerate(images,1):self.assertEqual(img.read_bytes(),z.read(f'ppt/media/image{i}.png'))
   reader=n.PdfReader(pdf);self.assertEqual(len(reader.pages),10)
   for page,img in zip(reader.pages,images):
    embedded=Image.open(io.BytesIO(list(page.images)[0].data)).convert('RGB');original=Image.open(img).convert('RGB');self.assertEqual(embedded.tobytes(),original.tobytes())
    self.assertAlmostEqual(float(page.mediabox.width)/float(page.mediabox.height),16/9,places=5)
 def test_text_overlay_does_not_use_bitmap_fast_path(self):
  src=n.INBOX/'NeoLife_All-C_och_C-vitamin_i_vardagen_(2).pptx'
  if not src.exists():self.skipTest('Original supplied deck is not available on this machine')
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);deck=root/'overlay.pptx'
   with zipfile.ZipFile(src) as original,zipfile.ZipFile(deck,'w') as changed:
    for name in original.namelist():
     data=original.read(name)
     if name=='ppt/slides/slide1.xml':
      shape=b'<p:sp><p:nvSpPr><p:cNvPr id="3" name="QA Overlay"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="6000000" cy="1000000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr sz="2400"/><a:t>QA_OVERLAY</a:t></a:r></a:p></p:txBody></p:sp>'
      data=data.replace(b'</p:spTree>',shape+b'</p:spTree>')
     changed.writestr(name,data)
   _,method,pdf=n.slides(deck,root/'slides');self.assertEqual(method,'libreoffice-pdf-render')
   text=subprocess.check_output(['pdftotext',str(pdf),'-']).decode();self.assertIn('QA_OVERLAY',text)
if __name__=='__main__':unittest.main()
