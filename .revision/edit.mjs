import {Presentation,PresentationFile,FileBlob} from 'file:///C:/Users/PC/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/@oai/artifact-tool/dist/artifact_tool.mjs'
import {defineLayoutSlot,fillLayoutSlot,addSlideNumber} from 'file:///C:/Users/PC/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations/container_tools/native_layout_slots.mjs'
import {makeSpeakerNotesParagraphs,finalizePresentation,applyPresentationChartFont} from 'file:///C:/Users/PC/.codex/plugins/cache/openai-primary-runtime/presentations/26.1221.11919/skills/presentations/container_tools/artifact_tool_utils.mjs'
import fs from 'node:fs';import path from 'node:path'
const json=f=>JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''))
const N='#112F42',T='#007963',X='#225CC5',V='#7643B6',R='#CB2333',G='#496372',W='#FFFFFF',pale='#E4F5F0',F='Arial',fontPolicy={basis:'design',families:[F]},none={style:'solid',fill:'none',width:0}
const pos=(left,top,width,height)=>({left,top,width,height}),style=(pt,color=N,bold=false,alignment='left')=>({fontSize:pt*4/3,typeface:F,color,bold,alignment,verticalAlignment:'middle',autoFit:'none',wrap:'square',insets:{left:0,right:0,top:0,bottom:0}})
function box(str,x,y,w,h,pt=17,c=N,b=false,align='left',fill='none',name='Text',geo='textbox'){
let o=s.shapes.add({name,geometry:geo,position:pos(x,y,w,h),fill,line:none});if(str){o.text=str;o.text.style=style(pt,c,b,align)}return o}
const label=(str,x,y,w,c=N)=>box(str,x,y,w,34,15,c,true),node=(str,x,y,w,h=70,c=N,bg=pale,pt=15)=>box(str,x,y,w,h,pt,c,true,'center',bg,'Diagram node','rect')
function link(a,b,color=G,fromSide='right',toSide='left',arrow=true){return s.shapes.connect(a,b,{kind:'straight',fromSide,toSide,line:{style:'solid',fill:color,width:2.5},...(arrow?{tail:{type:'triangle',width:'med',length:'med'}}:{})})}

let P=await PresentationFile.importPptx(await FileBlob.load('../capstone project/Presentation/Energy Consumption Prediction for Educational Buildings.pptx')),s
const layout=P.slides.items[14].layout
function add(t,citation){
 s=P.slides.add({layoutId:layout.id});s.background.fill=W
 box('DISCUSSION',56,24,1070,30,13,T,true)
 box(t,56,61,1170,63,30,N,true,'left','none','Title')
 box(citation,56,664,1098,25,10.5,G)
}
add('Why did the tree models outperform the LSTM?','Model inputs from the capstone technical report, section 7. The comparison did not isolate the effect of architecture.')
box('XGBoost',56,150,150,42,20,X,true)
box('and',193,150,62,42,19,N)
box('LightGBM',257,150,201,42,20,T,true)
box('LSTM',665,150,300,42,20,V,true)
for(let k of [0,1]){
 const x=k?665:56,col=k?V:T,bg=k?'#EFE9FB':pale
 const rows=k?['24 hours of weather, calendar and building data','Two LSTM layers learn patterns across hours','128 hidden values join 16 building ID values','Hourly estimate from context and identity']:['Past readings for the same building and meter','24 h and 168 h lags capture daily and weekly cycles','Trees combine recent averages with weather and time','Hourly estimate from weighted tree outputs']
 let prev
 rows.forEach((v,j)=>{let cur=node(v,x,211+j*89,555,63,j===3?W:N,j===3?col:bg,14.5);if(prev)link(prev,cur,col,'bottom','top');prev=cur})
}
box('The trees could use last week’s reading directly. The LSTM saw no past meter values, which may explain part of the performance gap.',56,560,1166,82,18,N,true)
add('When does meter history become leakage?','Tree model implementation, sections 2 and 5. Hyndman and Athanasopoulos, Forecasting: Principles and Practice, chapter 5.')
box('Recent use can reflect physical conditions even when those features earn little additional gain.',56,129,1170,48,17)
let chain=[node('Building size and thermal properties\nWeather and occupancy\nHVAC operation and schedules',56,208,364,109,N,pale,14.5),node('Past meter\nreadings',466,208,209,109,N,pale,16),node('Lags and rolling\nstatistics',721,208,230,109,N,pale,16),node('Predicted\nconsumption',997,208,224,109,W,T,16)]
for(let j=1;j<4;j++)link(chain[j-1],chain[j],T)
box('For November 15, the 24-hour lag comes from November 14 and the 168-hour lag from November 8.',56,337,1172,57,16,N,true)
box('Rolling origin',56,420,550,45,20,T,true);box('Fixed origin on October 31',665,420,555,45,20,N,true)
box('Each new reading updates the history. Both lags are valid if they arrive in time, limiting the buildup of forecast errors.',56,466,545,106,16)
box('Both actuals are still in the future. A recursive forecast must use earlier predictions instead, so errors can accumulate.',665,466,555,106,16)
box('Temporal leakage is determined by information availability at the forecast origin.',56,588,1170,58,19,T,true)
const notes=json('notes.json')
for(let [i,o] of P.slides.items.entries()){
 let {cues,sources}=notes[i]
 o.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources})
}
await (await PresentationFile.exportPptx(P)).save('stage.pptx')

