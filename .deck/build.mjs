import {Presentation,PresentationFile,FileBlob} from 'file:///C:/Users/PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs'
import {defineLayoutSlot,fillLayoutSlot,addSlideNumber} from 'file:///C:/Users/PC/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations/container_tools/native_layout_slots.mjs'
import {makeSpeakerNotesParagraphs,finalizePresentation,applyPresentationChartFont} from 'file:///C:/Users/PC/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations/container_tools/artifact_tool_utils.mjs'
import fs from 'node:fs';import path from 'node:path'
const json=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''))
const [hours,actual,pred,hist,loss]=json('data.json'),profile=json('profiles.json'),P=Presentation.create({slideSize:{width:1280,height:720}}),N='#112F42',T='#007963',X='#225CC5',V='#7643B6',R='#CB2333',G='#496372',W='#FFFFFF',pale='#E4F5F0',F='Arial',fontPolicy={basis:'design',families:[F]},none={style:'solid',fill:'none',width:0}
let s,src=[],notes=fs.readFileSync('notes.txt','utf8').trim().split(/\r?\n/),i=0
const pos=(left,top,width,height)=>({left,top,width,height}),style=(pt,color=N,bold=false,alignment='left')=>({fontSize:pt*4/3,typeface:F,color,bold,alignment,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:{left:0,right:0,top:0,bottom:0}})
let master=P.masters.add('Campus'),layout=P.layouts.add('Research');layout.setParentLayoutId(master.id)
let title=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:pos(56,61,1170,63),style:style(30,N,true)})
addSlideNumber(master,{position:pos(1160,662,62,30),style:style(12,G,true,'right')})
function box(str,x,y,w,h,pt=17,c=N,b=false,align='left',fill='none',name='Text',geo='textbox'){
let o=s.shapes.add({name,geometry:geo,position:pos(x,y,w,h),fill,line:none});if(str){o.text=str;o.text.style=style(pt,c,b,align)}return o}
const label=(str,x,y,w,c=N)=>box(str,x,y,w,34,15,c,true),node=(str,x,y,w,h=70,c=N,bg=pale,pt=15)=>box(str,x,y,w,h,pt,c,true,'center',bg,'Diagram node','rect')
function link(a,b,color=G,fromSide='right',toSide='left',arrow=true){return s.shapes.connect(a,b,{kind:'straight',fromSide,toSide,line:{style:'solid',fill:color,width:2.5},...(arrow?{tail:{type:'triangle',width:'med',length:'med'}}:{})})}
function pic(f,x,y,w,h,alt){s.images.add({blob:fs.readFileSync(f+'.png'),contentType:'image/png',position:pos(x,y,w,h),alt,fit:'contain'})}
function slide(section,t,source,color=T){
s=P.slides.add(t?{layoutId:layout.id}:{});s.background.fill=W
let [time,obj,talk,read,find,qa,trans,ref]=notes[i++].split('~')
s.speakerNotes.text=makeSpeakerNotesParagraphs({cues:['Objective ('+time+'). '+obj,'Suggested delivery. '+talk,'Guide the audience. '+read,'Key finding. '+find,'Transition. '+trans,'Q&A preparation only. '+qa],sources:[ref]})
if(!t)return
box(section,56,24,1070,30,13,color,true);fillLayoutSlot(s,title,t)
box(source,56,664,1098,25,10.5,G)
}
function table(rows,x,y,widths,rh,col=N,highlight=-1,sz=14){
let t=s.tables.add({rows:rows.length,columns:widths.length,left:x,top:y,width:widths.reduce((a,b)=>a+b),height:rh*rows.length,columnWidths:widths,values:rows})
t.styleOptions={headerRow:false,bandedRows:false};t.borders.assign({style:'solid',fill:W,width:1})
rows.forEach((row,r)=>{t.rows[r].height=rh;row.forEach((v,j)=>{let c=t.getCell(r,j);c.fill=!r?col:r===highlight?'#CDEFE4':r%2?'#EDF3F6':'#F7FAFB';c.anchor='center';c.margins={left:11,right:11,top:3,bottom:3};c.text.style=style(sz,!r?W:r===highlight?T:N,!r||r===highlight,j&&x!==56||j&&widths.length>2?'right':'left')})});return t}
function chart(type,x,y,w,h,cats,series,source,max,fmt,colors,dir='bar',gap=55){
let line=type==='line',ts={typeface:F,fontSize:16,fill:N},ch=s.charts.add(type,{position:pos(x,y,w,h),categories:cats,series:series.map(([name,values,c])=>({name,values:values.map(x=>+x.toFixed(9)),fill:c,...(line?{line:{style:'solid',fill:c,width:4},smooth:false}:{}),...(colors?{points:colors.map((fill,idx)=>({idx,fill}))}:{})})),hasLegend:line,...(line?{legend:{position:'bottom',textStyle:ts}}:{barOptions:{direction:dir,grouping:'clustered',gapWidth:gap}}),xAxis:{textStyle:ts},yAxis:{min:0,max,textStyle:ts,majorGridlines:{style:'solid',fill:'#DCE6EB',width:1},...(fmt?{tickLabelPosition:'none'}:{})},...(fmt?{dataLabels:{showValue:true,position:'outEnd',numberFormatCode:fmt,numberFormatSourceLinked:false,textStyle:{...ts,bold:true}}}:{})})
applyPresentationChartFont(ch,{fontFamily:F});src.push(source);return ch}
const flow=(a,c)=>a.forEach((o,i)=>{if(i)link(a[i-1],o,c)})
function pair(x,y,w,h,b,c=T){label(h,x,y,w,c);box(b,x,y+41,w,78,17,N)}
slide()
pic('ga',56,47,77,78,'General Assembly')
pic('cover',601,19,675,675,'Illustration of a campus with rooftop cooling equipment and a demand curve')
box('Data Science Capstone Project',56,169,550,49,19,T,true)
box('Energy Consumption\nPrediction for\nEducational Buildings',54,224,570,221,38,N,true,'left','none','Title')
box('Talal Al Othman',56,524,530,54,24,N,true)
box('General Assembly     /     DSBPT4',56,585,530,38,15,G)
slide('INTRODUCTION','Campus electricity use rises on weekday mornings','ASHRAE Great Energy Predictor III, 2016 education meters. Site 0 electricity uses a different unit and is excluded here.')
label('Median electricity use by hour of day (kWh)',56,163,740)
chart('line',50,221,711,366,hours,[['Weekday',profile[0][0],T],['Weekend',profile[0][1],'#DC6943']],'2016 train_merged.parquet. Median electricity by hour and weekend flag, excluding site 0.',150)
box('129.7 kWh',806,187,410,76,36,T,true)
box('Weekday noon median, compared with 84.4 kWh on weekends.',807,270,409,92,18)
box('Weather, building size and class schedules can all affect demand.',807,384,412,95,17)
box('An hourly estimate helps staff identify unusual use and review potential costs.',807,502,412,110,17)
slide('PROBLEM AND AIM','What should one building use in a given hour?','Study scope and operational assumptions from the capstone technical report, sections 3 and 6.')
box('The problem',56,177,510,54,25,R,true)
box('A campus total can hide a sudden change in one building’s cooling or heating demand.',56,245,496,165,23)
box('The project aim',636,177,570,54,25,T,true)
box('Compare three models that estimate one hourly reading for each building and meter.',636,245,545,165,23)
flow([node('Building, meter\nand time',56,480,249),node('Weather and\navailable history',357,480,252),node('Expected\nmeter reading',661,480,244,70,W,T),node('Facilities review of\nunusual readings',957,480,265)],T)
box('The study uses weather from the target hour. Advance forecasts would need weather predictions.',56,590,1168,48,16,G)
slide('DATA SUMMARY','The education subset covers 8.17 million readings in 2016','ASHRAE Great Energy Predictor III. The 2017–2018 competition test data have no observed target.')
;[['8,165,504','observations'],['549','education buildings'],['15','sites'],['959','building and meter pairs']].forEach(([a,b],i)=>{let x=[56,403,716,914][i];box(a,x,150,300,72,34,T,true);box(b,x,226,314,38,16)})
let a=node('Building metadata\nArea, year and floors',56,330,300,92),b=node('Meter readings\nBuilding, meter and hour',475,330,327,92,W,N),c=node('Site weather\nTemperature, wind and rain',916,330,306,92)
link(a,b);link(c,b,G,'left','right');box('Building ID',300,278,225,39,14,G,true,'center');box('Site ID and hour',730,278,252,39,14,G,true,'center')
;[['Meters','Electricity, chilled water, steam and hot water'],['Time features','Hour, weekday, season and business hours'],['Target','Hourly meter reading in kWh or equivalent. Site 0 reports electricity in kBTU.']].forEach(([m,d],j)=>{box(m,56,465+j*58,195,45,17,T,true);box(d,260,465+j*58,965,45,17)})
slide('EXPLORATORY ANALYSIS','Large readings and gaps shaped data preparation','Distribution from 3,724,516 training rows, 1 January to 18 June 2016. Zero and sequence counts cover all of 2016.')
label('Readings per log interval (thousands)',56,164,650)
chart('bar',50,223,655,318,hist.slice(0,17).map((_,i)=>String(i)),[['Thousands of readings',hist.slice(0,17).map(v=>v/1000),T]],'First LSTM training period. Histogram of log(1 + reading), bin width 1, thousands of observations.',900,null,null,'column',12)
box('Lower edge of each log(1 + reading) interval',56,555,655,40,14,G,false,'center')
pair(755,151,460,'Skewness fell from 45.53 to −0.33','The log transform compresses extreme readings while keeping zeros.')
pair(755,319,460,'790,418 measured zeros','The analysis kept these readings. Missing hours stayed empty.')
pair(755,485,460,'149,969 ineligible hours','Each gap restarts the 24-hour LSTM window.')
slide('MODELING APPROACH','How the models learned from earlier months','RMSLE means root mean squared logarithmic error. Each validation fold trains on earlier observations only.')
label('Shared preparation',56,150,440)
flow(['Join meter, building\nand weather data','Fill weather gaps\nand flag missing data','Add calendar fields\nand log the target','Split by date before\nmodel tuning'].map((v,j)=>node(v,56+j*300,202,265,80)),T)
label('January–October 2016 development',56,319,685)
label('November–December holdout',868,319,358)
;[['XGBoost',X,'37 inputs with meter history','3 × 30 days'],['LightGBM',T,'37 inputs with meter history','3 × 30 days'],['LSTM',V,'Scaled 24-hour sequences','3 × 45 days']].forEach(([m,c,d,f],j)=>{let y=370+58*j;box(m,56,y,156,46,17,c,true);box(d,222,y,365,46,16);box(f,608,y,164,46,16,c,true)})
box('Use expanding time-series cross-validation, then refit each model.',56,549,765,40,15,G)
box('Match predictions by building, meter and hour.',868,370,350,90,18)
box('Compare RMSLE',868,483,353,44,19,T,true)
box('Lower scores mean smaller errors on the log scale.',868,532,350,82,16)
box('The log scale reduces the influence of unusually large readings.',56,600,787,39,15,N,true)



function tree(light){
const C=light?T:X,M=light?'LightGBM':'XGBoost',bg=light?pale:'#E6EFFD'
slide(M.toUpperCase()+'    /    ARCHITECTURE',light?'LightGBM splits the leaf with the largest gain':'XGBoost adds depth-wise trees to correct errors','Tree model metadata and search results, 2016. The diagrams illustrate growth rules, not individual fitted trees.',C)
box('The 37 unscaled inputs include building and weather data, time, meter type and 24, 72 and 168-hour lags.',56,130,1164,53,17)
function dot(x,y,fill){return box('',x-11,y-11,22,22,12,N,false,'center',fill,'Tree node','ellipse')}
function draw(x,y){
const d=(dx,dy,p,fill=C)=>{let o=dot(x+dx,y+dy,fill);if(p)link(p,o,C,'bottom','top',false);return o}
let root=d(0,0),l=d(-51,53,root),r=d(51,53,root,light?'#A2B6BD':C)
d(-81,106,l);let n=d(-21,106,l)
if(light){d(-45,159,n);d(3,159,n)}else{d(21,106,r);d(81,106,r)}
}
draw(169,243);draw(453,243)
box('+',274,269,78,69,38,C,true,'center');box('+  …',551,270,115,67,33,C,true,'center')
box(light?'Tree 1':'Tree 1',61,420,216,39,15,C,true,'center');box('Tree 2',348,420,215,39,15,C,true,'center')
box(light?'1,500 trees':'200 trees',625,255,182,48,19,C,true,'center');box('Sum weighted\ncorrections',621,310,189,71,15,N,false,'center')
table(light?[['Setting','Selected'],['Trees','1,500'],['Leaf limit','63'],['Learning rate','0.07'],['Min. rows per leaf','100'],['L1 penalty','0.1']]:[['Setting','Selected'],['Trees','200'],['Max. depth','4'],['Learning rate','0.05'],['Growth','Depth-wise']],835,213,[242,145],light?45:54,C)
box(light?'Histogram bins speed up split searches. One branch can grow deeper while another stays shallow.':'Each tree corrects the running log estimate. The model gives priority to shallower nodes.',56,475,735,84,16)
box(light?'Randomized search tested 15 settings on 30% of development rows.':'Randomized search tested two settings on 5% of development rows.',56,563,1162,43,17,C,true)
box('Three 30-day validation folds guided selection. The final fit used 6,479,422 rows to predict log(1 + reading).',56,609,1160,38,14,G)
}
function perf(k){
const m=['XGBoost','LightGBM','LSTM'][k],c=[X,T,V][k],l=k===2,ref=['0.7084','0.55506','1.2084'][k],tuned=['0.5977','0.55273','1.1623'][k]
slide(m.toUpperCase()+'    /    PERFORMANCE', ['XGBoost relied most on the reading a day earlier','LightGBM split most often on daily variability','LSTM tuning lowered mean validation error by 3.82%'][k],l?'The LSTM holdout covers 1,364,798 of 1,379,020 readings. The loss curves show development data only.':'The first search trial serves as a reference because the project saved no separate '+m+' baseline. Holdout coverage was 97.94%.',c)
label('Mean cross-validation RMSLE',56,152,500)
chart('bar',50,204,473,166,['Tuned',l?'Baseline':'First trial'],[['Mean CV RMSLE',[+tuned,+ref],c]],m+' three-fold means from '+(l?'model_comparison.csv':m.toLowerCase()+'_cv_results.csv, first and selected trials.'),l?1.65:k?.76:.96,k===1?'0.00000':'0.0000',[c,'#A4B7C5'])
box(['0.1107 lower (15.63%)','0.00233 lower (0.42%)','0.0461 lower (3.82%)'][k],56,383,499,50,20,c,true)
label('November–December holdout',56,468,501)
box(['0.5697','0.5319','1.6308'][k]+' RMSLE',56,511,500,68,29,c,true)
box(['MAE 691.83      RMSE 94,282','MAE 708.62      RMSE 91,774','MAE 843.42      RMSE 94,956'][k],56,587,510,37,15,G)
label(['Feature importance by normalized gain','Feature importance by split count','Log-scale mean squared error by epoch, fold 1'][k],573,152,655)
if(l)chart('line',565,205,655,282,loss[0].map((_,i)=>String(i+1)),[['Training',loss[0],V],['Validation',loss[1],'#CD621F']],'lstm_results/fold_1_Optuna.csv, epoch 1 to 9.',3)
else chart('bar',552,199,665,286,k?['24 h lag','168 h mean','24 h mean','24 h std. dev.']:['72 h lag','168 h lag','24 h mean','24 h lag'],[[k?'Splits':'Normalized gain',k?[6701,7128,7896,8881]:[.04961136,.08651422,.26062372,.5360864],c]],m+' fitted model, native feature importance, four leading features.',k?11000:.68,k?'#,##0':'0.0%')
box(['The prior day’s reading and mean together contributed 79.7% of normalized gain.','SHAP analysis showed that higher daily means generally raised estimates. Split counts alone do not show direction.','Validation loss reached its minimum at epoch 6. Training loss kept falling. The project recorded no LSTM feature attribution.'][k],575,507,640,121,17)
}
tree(false);perf(0);tree(true);perf(1)
slide('LSTM    /    ARCHITECTURE','The LSTM combines hourly context with building identity','Dimensions omit batch size. The embedding has 548 known building codes plus one reserved row. The sequence ends at the target hour.',V)
box('Long short-term memory layers track changes over 24 consecutive hours. A missing reading breaks the sequence.',56,133,1169,54,16)
let purple='#EFE9FB',a1=node('Hourly inputs\n24 × 39',56,219,199,75,V,purple),a2=node('LSTM layer 1\n24 × 128',303,219,199,75,V,purple),a3=node('LSTM layer 2\nFinal state 128',550,219,199,75,V,purple),a4=node('Building ID\n1 code',56,343,199),a5=node('Embedding\n549 × 16',303,343,199),a6=node('Concatenate\n128 + 16 = 144',550,343,199,70,W,V)
flow([a1,a2,a3],V);flow([a4,a5,a6],T);link(a3,a6,V,'bottom','top')
let h1=node('Dense + ReLU\n128 units',797,343,191,70,V,purple),h2=node('Dropout\n1.95%',1036,343,185,70,V,purple),h3=node('Dense + Softplus\n1 log reading',1036,219,185,75,V,purple,14),h4=node('Inverse log\nHourly reading',797,219,191,75,W,N)
flow([a6,h1,h2],V);link(h2,h3,V,'top','bottom');link(h3,h4,V,'left','right')
table([['Optimizer','Learning rate','Batch','Weight decay'],['AdamW','0.002521','256','1.96 × 10⁻⁶']],56,471,[159,171,108,173],51,V)
box('Optuna tested 10 configurations on fold 1.',56,585,614,47,16,V,true)
box('Training folds set the scaling values. Site and meter use one-hot encoding. Cyclical features use sine and cosine pairs.',708,460,510,120,16)
box('The network receives no past meter values.',708,584,515,51,15,V,true)
perf(2)
slide('MODEL SELECTION','LightGBM had the lowest error on matched readings','Tree references use first search trials. LSTM uses its baseline. Validation schedules differ. MAE and RMSE mix recorded units.')
box('November–December 2016 holdout, 1,350,594 shared building, meter and hour combinations',56,132,1160,48,17)
chart('bar',48,194,564,219,['LSTM','XGBoost','LightGBM'],[['Matched RMSLE',[1.6378,.5697,.5319],T]],'Matched holdout, lstm_results/matched_holdout.csv. Lower RMSLE is better.',2.2,'0.0000',[V,X,T])
box('6.6% lower RMSLE than XGBoost',647,204,580,65,23,T,true)
box('LightGBM also had the lowest RMSE. XGBoost had the lowest mean absolute error.',647,273,567,86,16)
box('The LSTM covered 14,204 additional readings before matching.',647,354,569,67,15,G)
table([['Model','CV reference','Tuned CV','CV drop','Holdout RMSLE','MAE','RMSE','Fit time'],['LightGBM','0.5551','0.5527','0.42%','0.5319','708.62','91,774','55 s'],['XGBoost','0.7084','0.5977','15.63%','0.5697','691.83','94,282','72 s'],['LSTM','1.2084','1.1623','3.82%','1.6378','850.16','95,454','87 s']],56,441,[152,157,135,124,186,132,139,143],47,N,1,13.5)
slide('BUSINESS IMPLICATIONS','Where a facilities team could use hourly estimates','Building 1232 on 27 December 2016. The project measured prediction error. Energy savings and cost reductions remain untested.')
label('Chilled water by hour, building 1232 (kWh equivalent)',56,164,727)
chart('line',49,223,674,298,hours,[['Observed',actual,N],['LightGBM',pred,T]],'tree_model_holdout_predictions.parquet. Building 1232, chilled water, 27 December 2016.',1400)
box('At 19:00, the meter read 1,197.45. LightGBM estimated 67.96 with zeros at all three lag times.',56,539,678,91,16,N,true)
pair(777,152,440,'Facilities review','Check the meter and equipment schedule when demand jumps.')
pair(777,318,440,'Cost management','Apply verified tariffs to estimate the cost of unexpected use.')
pair(777,476,440,'Capacity planning','Test forecasts with predicted weather before scheduling plant capacity.')
slide('LIMITATIONS AND NEXT STEPS','What would make these estimates useful in practice?','Capstone technical report, sections 9–11. The official comparison retains all eligible readings.')
table([['Study limitations','Future improvements'],['One year of data and no direct occupancy records','Add more years, class schedules and occupancy data.'],['Weather fills can use later observations.','Test forecasts using only data available at prediction time.'],['Meter gaps interrupt history and hide load changes.','Test a fallback model and flag low-confidence estimates.'],['One steam meter accounts for 99.956% of LightGBM’s squared error.','Verify units and meter logs. Track errors by service and explain large misses.']],56,161,[552,616],80,N,-1,16)
box('LightGBM led on hourly estimates when recent meter readings were available.',56,575,1168,76,20,T,true)
const candidatePath=path.resolve('draft.pptx')
await (await PresentationFile.exportPptx(P)).save(candidatePath)
fs.writeFileSync('sources.json',JSON.stringify(src))



const dir='C:/Users/PC/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations/container_tools/',workspaceDir=path.resolve('..'),finalPath=path.resolve('../capstone project/Presentation/Energy Consumption Prediction for Educational Buildings.pptx')
const result=await finalizePresentation({workspaceDir,candidatePath,finalPath,pythonExecutable:'C:/Users/PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:dir+'inspect_presentation_package_integrity.py',layoutValidatorPath:dir+'inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',...[7,9,11,13,15].flatMap(n=>['--require-native-table-slide',String(n)])],explicitTotalSlideCount:15,maxTotalSlideCount:15,requestedContentSlideCount:14,requiredNativeChartOwnerSlides:[2,5,8,10,12,13,14],requiredNativeTableOwnerSlides:[7,9,11,13,15],fontPolicy,materializeLiteralChartWorkbooks:true,chartSources:Object.fromEntries(src.map((v,i)=>['ppt/slides/charts/chart'+(i+1)+'.xml',v])),verifyArtifactToolImport:true,receiptPath:path.resolve('receipt.json')})
console.log('Done')
