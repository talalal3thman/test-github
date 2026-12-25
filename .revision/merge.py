from lxml import etree as E
import zipfile,io,json,openpyxl,copy
from openpyxl.styles import Font
from pathlib import Path
z=zipfile.ZipFile('../capstone project/Presentation/Energy Consumption Prediction for Educational Buildings.pptx')
stage=zipfile.ZipFile('stage.pptx')
files={k:z.read(k) for k in z.namelist()}
def xml(k):return E.fromstring(files[k])
def put(k,e):files[k]=E.tostring(e,encoding='UTF-8',xml_declaration=True,standalone=True)
def shp(root,n):
 return next(e for e in root.findall('.//{*}sp') if e.find('.//{*}cNvPr').get('id')==str(n))
def change(root,n,t,y=None,h=None,pt=None):
 a=shp(root,n);runs=a.findall('.//{*}t');runs[0].text=t
 for v in runs[1:]:v.text=''
 if y is not None:
  a.find('.//{*}xfrm/{*}off').set('y',str(y*9525));a.find('.//{*}xfrm/{*}ext').set('cy',str(h*9525))
 if pt:
  for v in a.findall('.//{*}rPr')+a.findall('.//{*}defRPr'):v.set('sz',str(int(pt*100)))
gain=json.load(open('gain.json'))
for no,model,ch,wid in [(8,'xgboost',4,3),(10,'lightgbm',6,5)]:
 k=f'ppt/slides/slide{no}.xml';r=xml(k)
 change(r,10,'Feature importance by normalized gain (%)')
 if no==8:change(r,12,'The 24-hour lag and the previous day’s mean accounted for 92.6% of total gain.')
 else:
  change(r,2,'The 24-hour lag contributed most to LightGBM’s gain')
  change(r,12,'The 24-hour lag and daily mean accounted for 92.1% of total gain. Higher daily means generally raised estimates in the SHAP analysis.')
 put(k,r)
 cats=['72 h lag','168 h lag','24 h mean','24 h lag'];vals=[round(v,13) for v in list(gain[model].values())[:4][::-1]]
 k=f'ppt/charts/chart{ch}.xml';r=xml(k)
 r.find('.//{*}ser/{*}tx/{*}v').text='Normalized Gain (%)'
 for name,vs in [('cat',cats),('val',vals)]:
  cells=r.findall('.//{*}ser/{*}'+name+'//{*}pt/{*}v')
  assert len(cells)==4
  for cell,v in zip(cells,vs):cell.text=str(v)
 for v in r.findall('.//{*}dLbls/{*}numFmt'):v.set('formatCode','0.0%');v.set('sourceLinked','0')
 r.find('.//{*}valAx/{*}scaling/{*}max').set('val','0.75')
 r.find('.//{*}valAx/{*}numFmt').set('formatCode','0%')
 r.find('.//{*}valAx/{*}numFmt').set('sourceLinked','0')
 r.find('.//{*}numCache/{*}formatCode').text='0.0%'
 put(k,r)
 k=f'ppt/embeddings/Microsoft_Excel_Worksheet{wid}.xlsx';wb=openpyxl.load_workbook(io.BytesIO(files[k]));ws=wb.active
 ws['B1']='Normalized Gain (%)';ws['A1']='Feature';ws.column_dimensions['B'].width=28
 for j,(c,v) in enumerate(zip(cats,vals),2):
  ws[f'A{j}']=c;ws[f'B{j}']=v;ws[f'B{j}'].number_format='0.0%'
 ws['A7']=f'Source: tree_results/{model}_model.pkl. Total split gain divided by the sum over all 37 inputs. Top four shown.'
 more=wb.create_sheet('All features')
 more.append(['Feature','Normalized Gain (%)'])
 for name,v in gain[model].items():more.append([name,v])
 more.append(['Total',sum(gain[model].values())]);more.append(['Source: '+model+'_model.pkl, fitted booster total gain.'])
 more.column_dimensions['A'].width=46;more.column_dimensions['B'].width=28
 for row in more.rows:
  for v in row:v.font=Font(name='Arial',size=11,bold=v.row in [1,39])
  if row[0].row>1:row[1].number_format='0.0000%'
 buf=io.BytesIO();wb.save(buf);files[k]=buf.getvalue()
k='ppt/slides/slide13.xml';r=xml(k)
change(r,6,'6.6% lower RMSLE than XGBoost',188,50,22)
change(r,7,'Training RMSLE was 0.4191. Holdout error rose 27% to 0.5319 but stayed within the validation range (0.5023–0.6083). Some overfitting is possible.',240,115,15)
change(r,8,'LightGBM led on RMSE, XGBoost on MAE. The LSTM covered 14,204 more readings.',355,68,14.5)
put(k,r)
pres=xml('ppt/presentation.xml');rels=xml('ppt/_rels/presentation.xml.rels');ct=xml('[Content_Types].xml')
for i in range(1,18):
 if i>15:
  k=f'ppt/slides/slide{i}.xml';files[k]=stage.read(k)
  for f in ['ppt/slides/_rels/slide','ppt/notesSlides/_rels/notesSlide']:
   files[f+str(i)+'.xml.rels']=files[f+'15.xml.rels'].replace(b'Slide15.xml',f'Slide{i}.xml'.encode()).replace(b'slide15.xml',f'slide{i}.xml'.encode())
  for stem in ['ppt/slides/slide','ppt/notesSlides/notesSlide']:
   q=copy.deepcopy(next(v for v in ct if v.get('PartName')=='/'+stem+'15.xml'));q.set('PartName','/'+stem+str(i)+'.xml');ct.append(q)
  rid='rId'+str(i+100)
  q=copy.deepcopy(next(v for v in rels if v.get('Target')=='slides/slide15.xml'));q.set('Id',rid);q.set('Target',f'slides/slide{i}.xml');rels.append(q)
  ids=pres.find('{*}sldIdLst');q=copy.deepcopy(ids[-1]);q.set('id',str(255+i));q.set('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id',rid);ids.append(q)
 k=f'ppt/notesSlides/notesSlide{i}.xml';old=xml(f'ppt/notesSlides/notesSlide{min(i,15)}.xml');new=E.fromstring(stage.read(k))
 def body(r):return next(a.find('{*}txBody') for a in r.findall('.//{*}sp') if a.find('.//{*}ph').get('type')=='body')
 b=body(old);b.getparent().replace(b,body(new));put(k,old)
put('ppt/presentation.xml',pres);put('ppt/_rels/presentation.xml.rels',rels);put('[Content_Types].xml',ct)
if 'docProps/app.xml' in files:
 r=xml('docProps/app.xml')
 for tag in ['Slides','Notes']:
  if r.find('{*}'+tag) is not None:r.find('{*}'+tag).text='17'
 put('docProps/app.xml',r)
import posixpath,re
for i in range(1,11):
 k=f'ppt/charts/chart{i}.xml';r=xml(k)
 link=xml(f'ppt/charts/_rels/chart{i}.xml.rels')[0].get('Target')
 x=files[posixpath.normpath(posixpath.join('ppt/charts',link))]
 w=E.fromstring(zipfile.ZipFile(io.BytesIO(x)).read('xl/worksheets/sheet1.xml'))
 cells={c.get('r'):c.findtext('{*}v') for c in w.findall('.//{*}c')}
 for series in r.findall('.//{*}ser'):
  v=series.find('{*}val');f=v.findtext('.//{*}f');col,idx=re.search(r'!\$([A-Z]+)\$(\d+)',f).groups()
  for p in v.findall('.//{*}pt'):
   old=p.find('{*}v');new=cells[col+str(int(idx)+int(p.get('idx')))]
   assert abs(float(old.text)-float(new))<1e-10,(old.text,new)
   old.text=new
 put(k,r)


with zipfile.ZipFile('candidate.pptx','w',zipfile.ZIP_DEFLATED) as out:
 for k,v in files.items():out.writestr(k,v)


