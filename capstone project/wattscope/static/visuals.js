const paths = {
  dashboard: '<rect x="3" y="3" width="7" height="7" rx="1.3"/><rect x="14" y="3" width="7" height="7" rx="1.3"/><rect x="3" y="14" width="7" height="7" rx="1.3"/><rect x="14" y="14" width="7" height="7" rx="1.3"/>',
  building: '<path d="M3 21h18M5 21V8l6-4v17m0-13h8v13M7.5 11h1m-1 4h1m5-4h2m-2 4h2m-2 3h2"/>',
  activity: '<path d="M2 12h4l3-7 4 14 3-7h6"/>',
  chart: '<path d="M3 3v18h18M7 15l4-4 3 2 6-7"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5 9-5ZM3 12l9 5 9-5M3 16l9 5 9-5"/>',
  database: '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v7c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12v7c0 1.7 3.6 3 8 3s8-1.3 8-3v-7"/>',
  moon: '<path d="M20.8 13.7a8.9 8.9 0 0 1-10.5-10.5 9 9 0 1 0 10.5 10.5Z"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19m0-14-1.5 1.5m-11 11L5 19"/>',
  download: '<path d="M12 3v12m-4-4 4 4 4-4M4 15v5h16v-5"/>',
  chevron: '<path d="m6 9 6 6 6-6"/>',
  search: '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 4 4"/>',
  reset: '<path d="M3 11a9 9 0 1 1 2 6M3 5v6h6"/>',
  calendar: '<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>',
  zap: '<path d="m13 2-9 12h7l-1 8 10-12h-7l1-8Z"/>',
  file: '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Zm0 0v6h6M8 13h8m-8 4h8"/>',
  table: '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M10 10v10"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5m0-8h.01"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  menu: '<path d="M4 6h16M4 12h16M4 18h16"/>',
  snow: '<path d="M12 2v20M3.3 7l17.4 10M3.3 17l17.4-10M9 4l3 3 3-3M9 20l3-3 3 3M3.5 10.5l4.1-1.1-1.1-4.1m14 8.2-4.1 1.1 1.1 4.1m3-8.2-4.1-1.1 1.1-4.1m-14 8.2 4.1 1.1-1.1 4.1"/>',
  steam: '<path d="M6 20c0-3 3-3 3-6s-3-3-3-6c0-2 1-3 2-4m3 16c0-3 3-3 3-6s-3-3-3-6c0-2 1-3 2-4m3 16c0-3 3-3 3-6s-3-3-3-6c0-2 1-3 2-4"/>',
  drop: '<path d="M12 2c3.6 5.4 7 8.6 7 12a7 7 0 0 1-14 0c0-3.4 3.4-6.6 7-12Z"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  trend: '<path d="m3 17 6-6 4 4 8-9m-6 0h6v6"/>',
  expand: '<path d="M9 3H3v6m12-6h6v6M3 15v6h6m12-6v6h-6"/>',
  peak: '<path d="m3 19 6-11 4 7 3-4 5 8H3Z"/>',
  check: '<path d="m4 12 5 5L20 6"/>',
};

export function icon(name) {
  return `<span class="ico" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">${paths[name] || paths.info}</svg></span>`;
}

export const meters = [
  {label:'Electricity', icon:'zap', color:'#119c72', dark:'#69d9a7'},
  {label:'Chilled Water', icon:'snow', color:'#3182b5', dark:'#77c9ed'},
  {label:'Steam', icon:'steam', color:'#b87539', dark:'#f3b574'},
  {label:'Hot Water', icon:'drop', color:'#8361b9', dark:'#c7abfa'},
];

export function art(canvas) {
  const ctx = canvas.getContext('2d');
  const draw = () => {
    if (!canvas.clientWidth || !canvas.clientHeight) return;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const ratio = Math.min(window.devicePixelRatio, 2);
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    const s = Math.min(width / 535, height / 245);
    const center = [width * .63, height * .72];
    const iso = ([x,y,z=0]) => [center[0] + (x-y)*s, center[1] + ((x+y)*.42 - z)*s];
    const paint = (points, stroke, weight = 1, fill) => {
      ctx.beginPath();
      points.map(iso).forEach(([x,y],i) => i ? ctx.lineTo(x,y) : ctx.moveTo(x,y));
      if (fill) {ctx.closePath(); ctx.fillStyle = fill; ctx.fill();}
      if (stroke) {ctx.strokeStyle = stroke; ctx.lineWidth = weight; ctx.stroke();}
    };
    for (let c=-280; c<=280; c+=15) {
      paint([[c,-250],[c,255]], 'rgba(105,211,168,.115)', .65);
      paint([[-260,c],[270,c]], 'rgba(105,211,168,.115)', .65);
    }
    for (const [x,y,rx,ry] of [[-110,-78,131,140],[-181,-90,62,152],[20,-127,121,73],[-95,74,190,45]]) {
      paint([[x,y],[x+rx,y],[x+rx,y+ry],[x,y+ry],[x,y]], 'rgba(145,231,188,.32)', .7);
    }
    const building = (x,y,w,d,h,accent=false) => {
      const edge = accent ? 'rgba(137,241,181,.88)' : 'rgba(103,207,164,.65)';
      const mesh = accent ? 'rgba(145,243,190,.49)' : 'rgba(102,202,163,.36)';
      const top = [[x,y,h],[x+w,y,h],[x+w,y+d,h],[x,y+d,h],[x,y,h]];
      paint([[x+w,y,0],[x+w,y+d,0],[x+w,y+d,h],[x+w,y,h],[x+w,y,0]],edge,1,'rgba(17,63,57,.93)');
      paint([[x,y+d,0],[x+w,y+d,0],[x+w,y+d,h],[x,y+d,h],[x,y+d,0]],edge,1,accent?'rgba(30,97,73,.87)':'rgba(19,71,59,.90)');
      paint(top,edge,1,accent?'rgba(43,117,85,.84)':'rgba(23,79,62,.94)');
      for(let z=9; z<h;z+=11) paint([[x,y+d,z],[x+w,y+d,z],[x+w,y,z]],mesh,.55);
      for(let a=9;a<w;a+=10) paint([[x+a,y+d,0],[x+a,y+d,h],[x+a,y,h]],mesh,.56);
      for(let a=9;a<d;a+=10) paint([[x+w,y+a,0],[x+w,y+a,h],[x,y+a,h]],mesh,.56);
      for(let a=1;a<=2;a++){
        const from = x + (a * w / 3) - 3;
        const z = h - 18 - a * 11;
        if (z > 9) paint([[from,y+d,z],[from+6,y+d,z],[from+6,y+d,z+6],[from,y+d,z+6]],null,1,accent?'rgba(193,249,128,.58)':'rgba(126,222,178,.36)');
      }
    };
    building(-83,-110,62,48,66);
    building(-29,-64,63,63,135,true);
    building(52,-105,52,54,80);
    building(-91,-10,57,54,48);
    building(43,-23,54,50,43);
    building(-32,19,53,47,34);
    const flows = [
      [[-182,51,1],[-77,51,1],[-77,5,1],[-35,5,1]],
      [[121,-115,1],[121,-32,1],[157,-32,1],[157,44,1],[75,44,1],[75,31,1]],
      [[-112,-91,1],[-111,-140,1],[72,-140,1],[72,-115,1]],
    ];
    ctx.shadowColor = '#9df4a1'; ctx.shadowBlur = 6;
    for(const route of flows){
      paint(route,'rgba(171,247,149,.79)',1);
      for(const point of [route[0],route[route.length-1]]){
        const [x,y] = iso(point); ctx.beginPath();ctx.arc(x,y,2.5*s,0,Math.PI*2);ctx.fillStyle='#b5ee8a';ctx.fill();
      }
    }
    ctx.shadowBlur = 0;
    for(const [x,y,h] of [[-109,-58,85],[107,-28,100],[25,-109,53],[-78,54,54]]){
      paint([[x,y,0],[x,y,h],[x+24,y,h]],'rgba(145,231,188,.34)',.7);
      const [dx,dy]=iso([x+24,y,h]);ctx.beginPath();ctx.arc(dx,dy,2*s,0,Math.PI*2);ctx.fillStyle='#8fe2be';ctx.fill();
    }
  };
  new ResizeObserver(draw).observe(canvas);
}

const months = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
const weekdays = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
const hours = Array.from({length:24}, (_,index) => `${String(index).padStart(2,'0')}:00`);
const hourTicks = hours.filter((_,index) => index % 4 === 0);
const themeColor = (meter, dark) => dark ? meter.dark : meter.color;
const shortUnit = unit => unit === 'kWh-equivalent' ? 'kWh-eq' : unit;
const faded = (hex, opacity = .13) => `rgba(${[1,3,5].map(i => parseInt(hex.slice(i,i+2),16)).join(',')},${opacity})`;
const hover = (text, units) => `${text}<br><b>%{y:,.2f} ${units}</b><extra>%{fullData.name}</extra>`;

function baseLayout(margin) {
  const vars = getComputedStyle(document.documentElement);
  const muted = vars.getPropertyValue('--muted').trim();
  const line = vars.getPropertyValue('--line').trim();
  const panel = vars.getPropertyValue('--panel').trim();
  const ink = vars.getPropertyValue('--ink').trim();
  const axis = {gridcolor:line, zerolinecolor:line, tickfont:{color:muted,size:10}, automargin:true};
  return {
    layout: {margin, paper_bgcolor:'transparent', plot_bgcolor:'transparent', font:{family:'Segoe UI, system-ui, sans-serif',color:muted,size:11}, showlegend:false, hoverlabel:{bgcolor:panel,bordercolor:line,font:{color:ink,size:12}}}, axis,
  };
}

function config(timeline = false) {
  return {responsive:true, displaylogo:false, displayModeBar:timeline ? 'hover' : false, scrollZoom:false,
    modeBarButtonsToRemove:['toImage','select2d','lasso2d'], doubleClick:'reset'};
}

function historicalRegions(data, dark) {
  const boundary = data.holdoutStart;
  if (!boundary) return [];
  const extent = {xref:'x',yref:'paper',y0:0,y1:1};
  const shade = {type:'rect',...extent,layer:'below',line:{width:0}};
  const end = `${data.end}T23:59:59`;
  const shapes = [];
  if (data.start < boundary) {
    shapes.push({...shade,x0:data.start,x1:data.end < boundary ? end : boundary,
      fillcolor:dark?'rgba(158,180,207,.09)':'rgba(97,116,151,.07)'});
  }
  if (data.end >= boundary) {
    shapes.push({...shade,x0:data.start < boundary ? boundary : data.start,x1:end,
      fillcolor:dark?'rgba(96,210,162,.12)':'rgba(15,126,93,.10)'});
  }
  if (data.start < boundary && data.end >= boundary) {
    shapes.push({type:'line',...extent,x0:boundary,x1:boundary,line:{color:dark?'#aac7bc':'#58786c',width:1.5,dash:'dash'}});
  }
  return shapes;
}

export function timeline(data, visible, dateTime, dark, showActual) {
  const dom = document.getElementById('trend-chart');
  const series = data.meters.filter(m => visible.has(m.id));
  const isMulti = series.length > 1;
  const firstActual = showActual && data.actualAvailable ? series.findIndex(m=>m.actualTrend) : -1;
  const overlay = firstActual >= 0;
  const actualColor = dark ? '#f1f4f8' : '#303b4d';
  const hourly = data.resolution==='hourly';
  const dates = hourly ? '%{customdata[0]}' : '%{customdata[0]} – %{customdata[1]}';
  dom.style.height = isMulti ? `${Math.max(420, series.length * 175 + 40)}px` : '';
  const {layout,axis} = baseLayout({l:58,r:18,t:overlay ? 40 : isMulti ? 26 : 14,b:38});
  layout.dragmode = 'zoom';
  layout.hovermode = 'x';
  layout.hoverdistance = -1;
  if (data.holdoutStart && series.length) layout.shapes = historicalRegions(data,dark);
  layout.uirevision = `${data.building.id}-${data.model}-${data.start}-${data.end}-${data.resolution}-${series.map(m=>m.id).join()}`;
  if (isMulti) layout.grid = {rows:series.length,columns:1,pattern:'independent',roworder:'top to bottom',ygap:.20};
  if (overlay) {
    layout.showlegend = true;
    layout.legend = {orientation:'h',x:0,y:1,yanchor:'bottom',itemclick:false,itemdoubleclick:false};
  }
  const traces = series.flatMap((metric,index) => {
    const color = themeColor(meters[metric.id],dark);
    const key = index ? String(index + 1) : '';
    layout[`xaxis${key}`] = {...axis,type:'date',showgrid:false,matches:index ? 'x' : undefined,showticklabels:index === series.length-1};
    const yTitle = isMulti ? `${metric.label} (${shortUnit(metric.unit)})` : shortUnit(metric.unit);
    layout[`yaxis${key}`] = {...axis,title:{text:yTitle,font:{size:10}},rangemode:'tozero',tickformat:'~s'};
    const labels = metric.trend.starts.map((start,i)=>[dateTime(start,hourly),dateTime(metric.trend.ends[i],hourly)]);
    const trace = {type:'scatter',x:metric.trend.starts,xaxis:`x${key}`,yaxis:`y${key}`,connectgaps:false};
    const prediction = {...trace,mode:metric.trend.values.filter(v=>v!==null).length===1?'lines+markers':'lines',
      name:overlay?'Predicted meter reading':metric.label,showlegend:index===0,y:metric.trend.values,
      customdata:labels.map((label,i)=>[...label,metric.trend.hours[i]]),
      hovertemplate:hover(dates+(hourly?'':'<br>%{customdata[2]} predicted hours'),metric.unit),
      line:{color,width:2},marker:{color,size:6},fill:'tozeroy',fillcolor:faded(color)};
    const actual = metric.actualTrend;
    if (!overlay || !actual) return [prediction];
    return [prediction,{...trace,mode:actual.values.filter(v=>v!==null).length===1?'lines+markers':'lines',
      name:'Actual meter reading',showlegend:index===firstActual,y:actual.values,
      customdata:labels.map((label,i)=>[...label,actual.hours[i]]),
      hovertemplate:hover(dates+(hourly?'':'<br>%{customdata[2]} recorded hours'),metric.unit),
      line:{color:actualColor,width:2,dash:'dash'},marker:{color:actualColor,size:6}}];
  });
  if (!overlay && !series.some(m=>m.count)) layout.annotations = [{xref:'paper',yref:'paper',x:.5,y:.55,text:traces.length?'No predictions for these dates':'Select a meter in the chart legend',showarrow:false}];
  return window.Plotly.react(dom,traces,layout,config(true));
}

export function patterns(metric, data, dark) {
  const color = themeColor(meters[metric.id],dark);
  const comparison = dark ? '#b3a2f3' : '#7f6dc0';
  const {layout,axis} = baseLayout({l:60,r:14,t:10,b:42});
  const hourAxis = {...axis,type:'category',tickmode:'array',tickvals:hourTicks,showgrid:false};
  const unitsAxis = {...axis,tickformat:'~s',title:{text:shortUnit(metric.unit),font:{size:10}},rangemode:'tozero'};
  const legend = {orientation:'h',x:0,y:1.17,font:{size:10}};
  const empty = {xref:'paper',yref:'paper',x:.5,y:.55,text:'No predicted readings in this selection',showarrow:false};
  const bars = Object.keys(metric.months).filter(year=>metric.months[year].some(v=>v!==null));
  const yearColors = {2016:comparison,2017:dark?'#537e70':'#9ccdb9',2018:color};
  const monthly = window.Plotly.react('monthly-chart',bars.map(year=>({type:'bar',name:year,x:months,y:metric.months[year],marker:{color:yearColors[year]},hovertemplate:hover(`%{x} ${year}`,metric.unit)})),
    {...layout,margin:{...layout.margin,t:31},barmode:'group',showlegend:true,legend,xaxis:{...axis,type:'category',categoryorder:'array',categoryarray:months,showgrid:false},yaxis:unitsAxis,annotations:bars.length?[]:[empty]},config());
  const heat = window.Plotly.react('heat-chart',metric.count?[{type:'heatmap',x:hours,y:weekdays,z:metric.heatmap,zmin:0,colorscale:[[0,dark?'#23382f':'#eaf7ef'],[.5,dark?'#357b60':'#8bd8ac'],[1,dark?'#8ce5b3':'#087a53']],xgap:2,ygap:2,hoverongaps:false,
    colorbar:{thickness:8,len:.87,outlinewidth:0,tickfont:{size:9},title:{text:shortUnit(metric.unit),side:'top',font:{size:9}}},
    hovertemplate:`%{y} at %{x}<br><b>%{z:,.2f} ${metric.unit}</b> / hour<extra></extra>`}]:[],
    {...layout,margin:{...layout.margin,l:44,r:8},xaxis:hourAxis,yaxis:{...axis,autorange:'reversed',showgrid:false},annotations:metric.count?[]:[empty]},config());
  const profiles = Object.keys(metric.profile).filter(group=>metric.profile[group].some(value=>value!==null));
  const profile = window.Plotly.react('profile-chart',profiles.map(group=>({type:'scatter',mode:'lines',name:group==='weekday'?'Weekdays':'Weekends',x:hours,y:metric.profile[group],line:{color:group==='weekday'?color:comparison,width:2,dash:group==='weekday'?'solid':'dash'},hovertemplate:hover('%{x}',metric.unit)})),
    {...layout,margin:{...layout.margin,t:31},xaxis:hourAxis,yaxis:unitsAxis,showlegend:true,legend,annotations:profiles.length?[]:[empty]},config());
  const breakdown = document.getElementById('breakdown-chart');
  const breakdownPanel = document.getElementById('breakdown-panel');
  breakdownPanel.hidden = data.meters.length < 2;
  if (breakdownPanel.hidden) return Promise.all([monthly,heat,profile]);
  const base = baseLayout({l:17,r:17,t:10,b:10});
  const details = {...base.layout,grid:{rows:data.meters.length,columns:1,pattern:'independent',ygap:.36},annotations:[]};
  const totals = data.meters.map((entry,index)=>{
    const key = index ? String(index+1) : '';
    details[`xaxis${key}`]={visible:false,range:[0,entry.total>0?entry.total*1.045:1],fixedrange:true};
    details[`yaxis${key}`]={visible:false,range:[-.5,.86],fixedrange:true};
    details.annotations.push({xref:`x${key} domain`,yref:`y${key}`,x:0,y:.64,xanchor:'left',showarrow:false,
      text:`<b>${entry.label}</b>`,font:{size:11}});
    const amount=entry.total===null?'Unavailable':`${new Intl.NumberFormat('en',{maximumFractionDigits:1}).format(entry.total)} ${entry.unit}`;
    details.annotations.push({xref:`x${key} domain`,yref:`y${key}`,x:1,y:.64,xanchor:'right',showarrow:false,text:amount,font:{size:10}});
    return {type:'bar',orientation:'h',x:[entry.total],y:[0],width:.34,xaxis:`x${key}`,yaxis:`y${key}`,marker:{color:themeColor(meters[entry.id],dark),cornerradius:4},hoverinfo:'skip'};
  });
  return Promise.all([monthly,heat,profile,window.Plotly.react(breakdown,totals,details,config())]);
}
