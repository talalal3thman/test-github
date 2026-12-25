import glob,zipfile,json,io,xml.etree.ElementTree as E
from PIL import Image,ImageChops
z=zipfile.ZipFile(glob.glob('../capstone project/Presentation/*Revised.pptx')[0])
notes=json.load(open('notes.json'))
assert z.testzip()==None
for i,vals in enumerate(notes,1):
 x=E.fromstring(z.read(f'ppt/notesSlides/notesSlide{i}.xml'));s=''.join(x.itertext())
 assert all(a in s for a in vals['cues']+vals['sources']),i
 assert 'undefined' not in s and '�' not in s
 print(i,len(s.split()),end=' ')
 if i<16 and glob.glob(f'new{i}.png'):
  print(ImageChops.difference(Image.open(f'new{i}.png').convert('RGB'),Image.open(f'old{i}.png').convert('RGB')).getbbox())
 else:print()
print('verified notes')

