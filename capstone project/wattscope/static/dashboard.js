import {art, icon, meters, patterns, timeline} from './visuals.js';

const $ = id => document.getElementById(id);
const one = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const fmt = new Intl.NumberFormat('en-US');
const decimal = new Intl.NumberFormat('en-US', {maximumFractionDigits:1});
const compact = new Intl.NumberFormat('en-US', {notation:'compact',maximumFractionDigits:2});
const dates = new Intl.DateTimeFormat('en-US',{timeZone:'UTC',month:'short',day:'numeric',year:'numeric'});
const hours = new Intl.DateTimeFormat('en-GB',{timeZone:'UTC',hour:'2-digit',minute:'2-digit',hourCycle:'h23'});
const dateTime = (stamp, withTime = false) => {
  const date = new Date(stamp.length===10 ? `${stamp}T00:00:00Z` : `${stamp}Z`);
  return `${dates.format(date)}${withTime ? `, ${hours.format(date)}` : ''}`;
};

const definitions = {
  building:['Building ID','The number assigned to a building in this dataset. For example, typing 1232 takes you directly to that building’s profile.'],
  site:['Site ID','A dataset code shared by buildings that use the same site weather data. It is an identifier, so a higher number has no special meaning.'],
  area:['Floor area','The building’s total recorded floor area in square feet (ft²). It describes the size of the building across all its floors.'],
  year:['Construction year','The construction year as recorded in the original building metadata. Some buildings have no recorded year.'],
  floors:['Floors','The number of floors recorded in the original building metadata.'],
  meter:['Meter','A device or data source that records a service such as electricity, chilled water, steam, or hot water. A building can have one or several meters.'],
  electricity:['Electricity','Electrical energy used over one hour. Most sites report electricity in kilowatt-hours. Site 0 reports it in thousands of British thermal units (kBTU).'],
  chilled:['Chilled Water','Energy delivered by chilled water, typically for cooling. The readings use the dataset’s energy-equivalent scale.'],
  steam:['Steam','Energy delivered as steam for services such as heating. The readings use the dataset’s energy-equivalent scale.'],
  hot:['Hot Water','Energy delivered by hot water for services such as heating. The readings use the dataset’s energy-equivalent scale.'],
  period:['Prediction period','The selected start and end dates are both included. Dates and hours follow the clock used in the dataset.'],
  prediction:['Prediction','An estimate from the trained model based on weather, time, and building details. A prediction may differ from the energy that was actually used.'],
  total:['Total predicted consumption','The sum of available hourly estimates for one meter in the selected dates. If any hours are missing, the total covers the remaining hours.'],
  daily:['Average daily consumption','The typical daily total for one meter. WattScope adds all 24 hours on each complete day and averages those totals.'],
  peak:['Peak hourly consumption','The largest predicted reading in any one hour. It helps you see when the model estimates the building’s energy use was highest.'],
  count:['Predictions generated','The number of hourly records with complete input windows. The count stays hourly when chart totals are grouped into days, weeks, or months.'],
  units:['Meter units','A kilowatt-hour (kWh) is the energy used by a 1,000-watt device running for one hour. Site 0 electricity uses kBTU. Thermal services keep their source energy-equivalent units. WattScope keeps meter totals separate.'],
  trend:['Consumption over time','Each point is the sum of readings in one hour, day, week, or month. Weeks start on Monday. In 2016, the chart compares predictions and actual readings over matching hours whenever both are available. Drag to zoom, and double-click the plot to reset.'],
  monthly:['Monthly comparison','Each bar adds hourly predictions for that month in the selected date range. A missing bar means no predictions for that month. If your selection covers part of a month, its bar is a partial total.'],
  heatmap:['Weekly heatmap','Each square shows average use at one time of the week, such as Mondays at 09:00. The color scale shows which times have higher predictions. Empty squares have no readings.'],
  dailyProfile:['Typical daily profile','Each line averages all readings for the same hour of the day. Weekdays and weekends are calculated separately so you can spot differences in the daily routine.'],
  insights:['Energy insights','These observations are calculated from model estimates. When both years overlap, the year-over-year comparison uses the same dates and hours in each year.'],
  rmsle:['RMSLE','Root mean squared logarithmic error measures differences after shrinking the very largest readings onto a log scale. Lower scores mean closer predictions. RMSLE is unitless.'],
  mae:['MAE','Mean absolute error averages the size of each miss, whether the model guessed high or low. A lower number indicates smaller errors. Here it pools numeric values from different meter scales.'],
  rmse:['RMSE','Root mean squared error gives larger misses more weight. Lower is better. Here it pools numeric values from different meter scales.'],
  r2:['R² score','This score compares the model’s squared errors with a baseline that always predicts the holdout average. Values closer to 1 are better. A value below zero means the average baseline had lower combined squared error.'],
  lstm:['LSTM','A long short-term memory network reads observations in sequence. Here it sees 24 hours of inputs, so conditions earlier in the day can influence the estimate for the final hour.'],
  predictionModel:['Prediction model','LightGBM uses recent consumption along with weather and building details. For 2017–2018, it feeds earlier estimates into later hours. The LSTM uses a 24-hour sequence of weather, calendar and building inputs.'],
};
const meterInfo = ['electricity','chilled','steam','hot'];
const periods = {2016:['2016-01-01','2016-12-31'],2017:['2017-01-01','2017-12-31'],2018:['2018-01-01','2018-12-31'],both:['2017-01-01','2018-12-31']};
const state = {catalog:null,building:null,filter:0,meters:new Set(),period:'both',resolution:'weekly',result:null,focus:0,visible:new Set(),serial:0,suggestIndex:-1,suggestions:[],running:false};
const plotly = new Promise((resolve,reject) => {
  const script = document.createElement('script');
  script.src = '/assets/plotly.js'; script.defer = true;
  script.onload = resolve; script.onerror = () => reject(new Error('The chart library could not be loaded.'));
  document.head.append(script);
});
plotly.catch(()=>{});

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
}
function decorate(root = document) {
  all('i[data-icon]',root).forEach(node => { node.innerHTML = icon(node.dataset.icon); });
  all('.info',root).forEach(node => {
    const [title] = definitions[node.dataset.info];
    node.type = 'button'; node.setAttribute('aria-label',`What is ${title}?`); node.innerHTML = icon('info');
  });
}
const infoButton = key => `<button type="button" class="info" data-info="${key}"></button>`;
const pressed = (button, value) => button.setAttribute('aria-pressed', String(value));
let noticeTimer;
function notice(message) {
  $('toast').textContent = message;
  $('toast').hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { $('toast').hidden = true; },3500);
}
function message(node, text = '') {
  node.hidden = !text;
  node.textContent = text;
}

async function get(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const issue = await response.json().catch(()=>null);
    throw new Error(issue?.error || 'WattScope could not connect to the local server.');
  }
  return response;
}

function chooseTheme(dark) {
  document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  $('theme').innerHTML = icon(dark?'sun':'moon');
  $('theme').setAttribute('aria-label',`Switch to ${dark ? 'light' : 'dark'} mode`);
  document.querySelector('meta[name="theme-color"]').content = dark ? '#101c19' : '#f1f5f2';
  try { localStorage.setItem('wattscope-theme', dark?'dark':'light'); } catch { /* optional persistence */ }
  if (state.result) renderGraphs().catch(error => notice(error.message));
}

function renderProfile() {
  const row = state.building;
  if (!row) return;
  const detail = (label, key, value) => `<div><dt>${label}${infoButton(key)}</dt><dd>${escapeHtml(value ?? 'Not available')}</dd></div>`;
  $('profile').innerHTML = `<div class="profile-head"><span class="tile-icon">${icon('building')}</span><div><h3>Building ${row.id}</h3><p>${escapeHtml(row.use)} building</p></div></div>
    <dl>${detail('Site ID','site',row.site)}${detail('Floor area','area',`${fmt.format(row.area)} ft²`)}${detail('Built','year',row.year)}${detail('Floors','floors',row.floors)}${detail('Available meters','meter',row.meters.length)}</dl>
    <div class="mini-meters">${row.meters.map(id=>`<span style="--meter-color:${meters[id].color}" title="${meters[id].label}">${icon(meters[id].icon)}${meters[id].label}</span>`).join('')}</div>`;
  decorate($('profile'));
}

function renderMeterControls() {
  const choices = state.building.meters;
  const render = (id, label, name, isSelected, color) => `<button class="chip" style="--meter-color:${color || 'var(--primary)'}" data-meter="${id}" type="button" aria-pressed="${isSelected}">${icon(name)}${label}</button>`;
  $('meter-options').innerHTML = [
    ...(choices.length>1 ? [render('all','All meters','layers',state.meters.size===choices.length)] : []),
    ...choices.map(id => `${render(id,meters[id].label,meters[id].icon,state.meters.has(id),meters[id].color)}${infoButton(meterInfo[id])}`),
  ].join('');
  all('.info',$('meter-options')).forEach(button=>button.classList.add('meter-help'));
  decorate($('meter-options'));
}

function chooseBuilding(row) {
  const wasDifferent = state.building?.id !== row.id;
  state.building = row;
  $('building-id').value = row.id;
  message($('search-error')); $('building-id').removeAttribute('aria-invalid');
  hideSuggestions();
  if (wasDifferent) state.meters = new Set([row.meters[0]]);
  renderProfile(); renderMeterControls(); updatePending();
}

function available() {
  const list = state.catalog?.buildings || [];
  return state.filter ? list.filter(row=>row.meters.length===state.filter) : list;
}
function typedId(value) { return value.trim().replace(/^building\s+/i,''); }
function matching(list, query) {
  return list.filter(row=>String(row.id).startsWith(typedId(query)));
}
function hideSuggestions() {
  $('suggestions').hidden = true;
  $('building-id').setAttribute('aria-expanded','false');
  $('building-id').removeAttribute('aria-activedescendant');
  state.suggestIndex = -1;
}
function renderSuggestions() {
  const query = $('building-id').value.trim();
  state.suggestions = query ? matching(available(),query).slice(0,7) : [];
  if (!state.suggestions.length) { hideSuggestions(); return; }
  state.suggestIndex = -1;
  $('building-id').removeAttribute('aria-activedescendant');
  $('suggestions').innerHTML = state.suggestions.map((row,index)=>`<button type="button" id="suggest-${index}" role="option" tabindex="-1" aria-selected="false" data-suggestion="${index}"><strong>Building ${row.id}</strong><small>${row.meters.length} ${row.meters.length===1?'meter':'meters'}</small></button>`).join('');
  $('suggestions').hidden=false;
  $('building-id').setAttribute('aria-expanded','true');
}
function searchBuilding() {
  if (!state.catalog) return;
  const id = typedId($('building-id').value);
  const row = /^[0-9]{1,5}$/.test(id) && state.catalog.buildings.find(building=>building.id===Number(id));
  if (!row) {
    message($('search-error'),id ? `Building ${id} is not in the Education catalog.` : 'Enter a Building ID, or browse the building catalog.');
    $('building-id').setAttribute('aria-invalid','true'); $('building-id').focus(); hideSuggestions(); return;
  }
  if (state.filter && row.meters.length!==state.filter) {
    message($('search-error'),`Building ${row.id} has ${row.meters.length} ${row.meters.length===1?'meter':'meters'}. Change the meter-count filter to select it.`);
    hideSuggestions(); return;
  }
  chooseBuilding(row);
}
function drawBrowse() {
  const query = $('browse-query').value;
  const rows = matching(available(),query);
  $('browse-count').textContent = `${fmt.format(rows.length)} ${rows.length===1?'building':'buildings'}`;
  $('browse-list').innerHTML = rows.map(row=>`<button type="button" data-building="${row.id}"><strong>Building ${row.id}</strong><small>Site ${row.site} · ${row.meters.length} ${row.meters.length===1?'meter':'meters'}</small></button>`).join('') || '<div class="empty-mini">No building matches this search.</div>';
}

function setPeriod(period) {
  state.period=period;
  $('custom-dates').hidden=period!=='custom';
  all('button',$('period-options')).forEach(button=>pressed(button,button.dataset.period===period));
  updatePending();
}
function requested() {
  const [start,end] = periods[state.period] || [$('start-date').value,$('end-date').value];
  return {building:state.building?.id,meters:[...state.meters].sort().join(','),start,end,resolution:state.resolution,model:$('prediction-model').value};
}
function applied() {
  const data=state.result;
  return {building:data.building.id,meters:data.meters.map(m=>m.id).join(','),start:data.start,end:data.end,resolution:data.resolution,model:data.model};
}
function updatePending() {
  const wanted = requested();
  const current = state.result && applied();
  const dirty = current && ['building','meters','start','end','model'].some(key=>wanted[key]!==current[key]);
  $('generate').disabled=state.running || !state.building;
  $('export').disabled=state.running || !state.result || Boolean(dirty);
  if ($('export').disabled) showExport(false);
  $('result-status').hidden=!state.result;
  if (state.result) {
    $('result-status').innerHTML=`<i data-icon="${dirty?'clock':'check'}"></i>${dirty?'Selection changed':'Predictions ready'}`;
    decorate($('result-status'));
  }
}
function showExport(open) {
  $('export-menu').hidden=!open;
  $('export').setAttribute('aria-expanded',String(open));
}

async function run(query = requested(), resolutionOnly = false) {
  if (query.building == null) return;
  if (!query.start || !query.end || query.start>query.end || query.start<state.catalog.start || query.end>state.catalog.end) {
    message($('form-message'),'Enter an ordered date range within 2016–2018.'); return;
  }
  const serial = ++state.serial;
  state.running=true; message($('form-message')); updatePending();
  $('predictions').setAttribute('aria-busy','true');
  $('generate').innerHTML=`<span class="spinner" aria-hidden="true"></span>${resolutionOnly?'Updating chart…':'Generating…'}`;
  if (!state.result) {
    $('result-empty').hidden=false;
    $('result-empty').innerHTML='<span class="spinner" aria-hidden="true"></span><strong>Generating predictions</strong><p>Running the trained model for the selected meter readings.</p>';
  }
  try {
    const response = await get(`/api/predictions?${new URLSearchParams(query)}`);
    const data = await response.json();
    if (serial!==state.serial) return;
    const last = state.result;
    state.result=data;
    if (!resolutionOnly && data.holdoutStart) $('show-actual').checked=true;
    const sameMeters = last?.building.id===data.building.id && last.meters.map(m=>m.id).join()===data.meters.map(m=>m.id).join();
    if (!sameMeters || !data.meters.some(m=>m.id===state.focus)) state.focus=data.meters[0].id;
    if (!sameMeters) state.visible=new Set(data.meters.map(m=>m.id));
    $('result-empty').hidden=true;
    $('result-body').hidden=false;
    renderResult();
    window.dispatchEvent(new CustomEvent('wattscope:predictions'));
  } catch (error) {
    if (serial!==state.serial) return;
    message($('form-message'),error.message);
    if (!state.result) {
      $('result-empty').innerHTML='<strong>Predictions could not load</strong><p></p>';
      one('p',$('result-empty')).textContent=error.message;
    }
  } finally {
    if (serial===state.serial) {
      state.running=false;
      $('generate').innerHTML=`${icon('zap')}<span>Generate Predictions</span>`;
      $('predictions').setAttribute('aria-busy','false');
      updatePending();
    }
  }
}

function metricCard(label, type, key, value, unit, note, spark = '') {
  return `<article class="panel metric-card${spark?' with-spark':''}"><div class="metric-title"><span class="tile-icon">${icon(type)}</span>${label}${infoButton(key)}</div><div class="metric-value" title="${escapeHtml(value===null?'Unavailable':`${decimal.format(value)} ${unit}`)}">${value===null?'—':escapeHtml(Number.isInteger(value)&&!unit?fmt.format(value):compact.format(value))}${value===null||!unit?'':`<small>${escapeHtml(unit)}</small>`}</div><p class="metric-note">${escapeHtml(note)}</p>${spark}</article>`;
}
function sparkline(values) {
  const availableValues=values.filter(v=>v!==null);
  const step=Math.max(1,Math.ceil(availableValues.length/28));
  const samples=availableValues.filter((_,index)=>index % step===0);
  if (samples.length<2) return '';
  const low=Math.min(...samples), high=Math.max(...samples), range=high-low || 1;
  const points=samples.map((value,index)=>`${1+index*51/(samples.length-1)},${19-(value-low)*17/range}`).join(' ');
  return `<svg class="spark" viewBox="0 0 54 21" aria-hidden="true"><polyline points="${points}" fill="none" stroke="currentColor" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
}
function renderHistoricalErrors(meter) {
  const panel = $('historical-errors');
  const errors = meter.historicalErrors;
  panel.hidden = !errors;
  if (!errors) return;
  const score = value=>value===null?'—':value.toFixed(4);
  const rows = [['Training (in-sample)',errors.training],['Holdout (out-of-sample)',errors.holdout]];
  panel.innerHTML = `<table class="data-table"><caption>Hourly prediction errors · ${escapeHtml(meter.label)}</caption>
    <thead><tr><th scope="col">Period</th><th scope="col">Paired hours</th><th scope="col">RMSLE</th><th scope="col">MAE (${escapeHtml(meter.unit)})</th><th scope="col">RMSE (${escapeHtml(meter.unit)})</th></tr></thead>
    <tbody>${rows.map(([label,row])=>`<tr><th scope="row">${label}</th><td>${fmt.format(row.hours)}</td><td>${score(row.rmsle)}</td><td>${score(row.mae)}</td><td>${score(row.rmse)}</td></tr>`).join('')}</tbody></table>`;
}
function renderResult() {
  const data=state.result;
  const meter=data.meters.find(m=>m.id===state.focus);
  const shortUnit=meter.unit==='kWh-equivalent'?'kWh-eq':meter.unit;
  $('result-context').textContent=`Building ${data.building.id} · ${data.modelLabel} · ${data.meters.length===1?meter.label:`${data.meters.length} meters`} · ${dateTime(data.start)} – ${dateTime(data.end)}`;
  const filled = data.meters.reduce((sum, entry) => sum + entry.seedFilledHours, 0);
  const has2016 = data.start < periods.both[0];
  const hasTest = data.end >= periods.both[0];
  const notes = [];
  if (hasTest) notes.push('Measured readings are unavailable for 2017–2018.');
  if (data.actualAvailable) notes.push('When both lines have a value, their totals use the same hours. Actual-only values show available readings.');
  else if (has2016 && !hasTest) notes.push('No actual readings are available for the selected meters and dates.');
  else if (has2016) notes.push('Select dates within 2016 to compare with actual meter readings.');
  if (data.holdoutStart) {
    notes.push('January–October shows in-sample training results. November–December shows out-of-sample holdout results.');
    if (data.start < data.holdoutStart && data.end >= data.holdoutStart) notes.push('The vertical line marks November 1, the start of the holdout.');
  }
  const seed = filled ? ` Historical medians filled ${fmt.format(filled)} missing starting meter-hours.` : '';
  if (data.model === 'lightgbm' && has2016) notes.push('For 2016, LightGBM uses earlier measured readings as inputs.');
  if (data.model === 'lightgbm' && hasTest) notes.push('LightGBM feeds earlier predictions into later hours.' + seed);
  $('prediction-note').textContent = notes.join(' ');
  $('actual-option').hidden=!data.actualAvailable;
  $('monthly-context').textContent = has2016 ? 'Monthly totals in the selected period' : '2017 and 2018 totals in the selected period';
  $('chart-description').textContent = data.meters.length===1 ? `${data.resolution[0].toUpperCase()+data.resolution.slice(1)} totals · ${meter.label} (${meter.unit})` : `${data.resolution[0].toUpperCase()+data.resolution.slice(1)} totals · Separate scales for each meter`;
  $('pattern-context').textContent=`${meter.label} · ${meter.unit}`;
  $('metric-focus').hidden=data.meters.length<2;
  $('focus-meter').innerHTML=data.meters.map(m=>`<option value="${m.id}" ${m.id===state.focus?'selected':''}>${m.label}</option>`).join('');
  $('metrics').innerHTML=[
    metricCard('Total predicted','zap','total',meter.total,shortUnit,meter.label,sparkline(meter.trend.values)),
    metricCard('Daily average','calendar','daily',meter.daily,shortUnit,`${fmt.format(meter.fullDays)} complete days`),
    metricCard('Peak hourly use','peak','peak',meter.peak,shortUnit,meter.peakTime?dateTime(meter.peakTime,true):'No available hour'),
    metricCard('Predictions generated','database','count',meter.count,'',`${fmt.format(meter.count)} of ${fmt.format(meter.expected)} hours`),
  ].join('');
  decorate($('metrics'));
  renderHistoricalErrors(meter);
  $('insights').innerHTML=meter.insights.map(item=>`<article class="panel insight"><div class="tile-icon">${icon(item.type)}</div><h3>${escapeHtml(item.title)}</h3><p>${escapeHtml(item.body)}</p></article>`).join('') || '<div class="panel empty-mini">Choose a longer period to see observations from the available predictions.</div>';
  all('button',$('resolution')).forEach(button=>pressed(button,button.dataset.resolution===data.resolution));
  drawLegend();
  renderGraphs().catch(error=>notice(error.message));
}
function drawLegend() {
  $('trend-legend').innerHTML=state.result.meters.map(m=>`<button type="button" class="key-button" data-visibility="${m.id}" aria-pressed="${state.visible.has(m.id)}" style="--meter-color:${meters[m.id].color}">${icon(meters[m.id].icon)}${m.label}</button>`).join('');
}
async function renderGraphs() {
  await plotly;
  const data=state.result;
  if(!data) return;
  const meter=data.meters.find(m=>m.id===state.focus);
  const dark=document.documentElement.dataset.theme==='dark';
  await Promise.all([timeline(data,state.visible,dateTime,dark,$('show-actual').checked),patterns(meter,data,dark)]);
}
async function renderTimeline() {
  await plotly;
  await timeline(state.result,state.visible,dateTime,document.documentElement.dataset.theme==='dark',$('show-actual').checked);
}

async function showPerformance() {
  const target=$('performance-body');
  try {
    const data = await (await get('/api/performance')).json();
    const tree = data.lightgbm;
    const matched = tree.matched;
    const metrics = [
      ['LightGBM holdout RMSLE','rmsle',matched.lightgbm.toFixed(4),'Lowest RMSLE in the capstone'],
      ['LSTM holdout RMSLE','rmsle',matched.lstm.toFixed(4),'Same measured hours'],
      ['LightGBM mean absolute error','mae',decimal.format(tree.mae),'Mixed source scales'],
      ['LightGBM root mean squared error','rmse',decimal.format(tree.rmse),'Mixed source scales'],
    ];
    const meterRows = data.perMeter.map(row => {
      const light = tree.perMeter.find(item => item.meter.toLowerCase() === row.meter.toLowerCase());
      return `<tr><th scope="row">${escapeHtml(row.meter)}</th><td>${light.RMSLE.toFixed(3)} <small>(${fmt.format(light.observations)} h)</small></td><td>${row.RMSLE.toFixed(3)} <small>(${fmt.format(row.observations)} h)</small></td></tr>`;
    }).join('');
    target.innerHTML=`<div class="metric-grid">${metrics.map(([title,key,value,note])=>`<article class="panel metric-card"><div class="metric-title"><span class="tile-icon">${icon('activity')}</span>${title}${infoButton(key)}</div><div class="metric-value">${value}</div><p class="metric-note">${note}</p></article>`).join('')}</div>
      <div class="panel"><p class="performance-note">The comparison uses the same ${fmt.format(matched.rows)} measured hours. LightGBM used earlier measured readings during this one-hour-ahead evaluation. Its 2017–2018 predictions reuse earlier estimates, and their error is unknown.</p>
      <table class="data-table"><caption>RMSLE by meter on each model’s eligible holdout hours</caption><thead><tr><th scope="col">Meter</th><th scope="col">LightGBM</th><th scope="col">LSTM</th></tr></thead><tbody>${meterRows}</tbody></table>
      <p class="performance-note">On all ${fmt.format(data.rows)} LSTM holdout rows, RMSLE was ${data.rmsle.toFixed(3)}, MAE was ${decimal.format(data.mae)}, RMSE was ${decimal.format(data.rmse)}, and R² was ${data.r2.toFixed(3)}.</p>
      <p class="performance-note">Saved mean cross-validation RMSLE was ${tree.cv.toFixed(3)} for LightGBM and ${data.cv.toFixed(3)} for LSTM.</p></div>`;
    decorate(target);
  } catch(error) { target.innerHTML='<div class="panel empty-mini"></div>'; one('div',target).textContent=error.message; }
}

function bind() {
  $('prediction-model').addEventListener('change', updatePending);
  $('building-id').addEventListener('input',()=>{message($('search-error'));$('building-id').removeAttribute('aria-invalid');renderSuggestions();});
  $('building-id').addEventListener('keydown',event=>{
    if(event.key==='Enter') {
      event.preventDefault();
      if(state.suggestIndex>=0) chooseBuilding(state.suggestions[state.suggestIndex]); else searchBuilding();
    }
    if(event.key==='Escape') hideSuggestions();
    if(['ArrowDown','ArrowUp'].includes(event.key) && !$('suggestions').hidden) {
      event.preventDefault();
      const length=state.suggestions.length;
      state.suggestIndex = state.suggestIndex<0 && event.key==='ArrowUp' ? length-1 : (state.suggestIndex+(event.key==='ArrowDown'?1:-1)+length)%length;
      all('button',$('suggestions')).forEach((node,i)=>node.setAttribute('aria-selected',String(state.suggestIndex===i)));
      $('building-id').setAttribute('aria-activedescendant',`suggest-${state.suggestIndex}`);
    }
  });
  $('suggestions').addEventListener('click',event=>{const item=event.target.closest('[data-suggestion]');if(item) chooseBuilding(state.suggestions[Number(item.dataset.suggestion)]);});
  $('search-button').addEventListener('click',searchBuilding);
  $('meter-filter').addEventListener('change',()=>{
    state.filter=Number($('meter-filter').value);
    message($('search-error'));
    if(state.filter && state.building.meters.length!==state.filter) {
      const first=available()[0];
      if(first) chooseBuilding(first);
    }
    if(!$('suggestions').hidden) renderSuggestions();
  });
  $('browse').addEventListener('click',()=>{$('browse-query').value='';drawBrowse();$('building-dialog').showModal();$('browse-query').focus();});
  $('browse-query').addEventListener('input',drawBrowse);
  $('browse-query').addEventListener('keydown',event=>{if(event.key==='Enter') one('button',$('browse-list'))?.click();});
  $('browse-list').addEventListener('click',event=>{
    const item=event.target.closest('[data-building]');
    if(item){chooseBuilding(state.catalog.buildings.find(row=>row.id===Number(item.dataset.building)));$('building-dialog').close();}
  });
  $('browse-close').addEventListener('click',()=>$('building-dialog').close());
  $('info-close').addEventListener('click',()=>$('explanation').close());
  for(const dialog of [$('building-dialog'),$('explanation')]) dialog.addEventListener('click',event=>{
    if(event.target!==dialog) return;
    const box=dialog.getBoundingClientRect();
    if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom) dialog.close();
  });
  $('controls').addEventListener('submit',event=>{event.preventDefault();run();});
  $('meter-options').addEventListener('click',event=>{
    const item=event.target.closest('[data-meter]'); if(!item) return;
    const choices=state.building.meters;
    if(item.dataset.meter==='all') state.meters=new Set(choices);
    else {
      const meter=Number(item.dataset.meter);
      if(state.meters.size===choices.length) state.meters=new Set([meter]);
      else if(!state.meters.has(meter)) state.meters.add(meter);
      else if(state.meters.size>1) state.meters.delete(meter);
    }
    renderMeterControls(); updatePending(); one(`[data-meter="${item.dataset.meter}"]`,$('meter-options'))?.focus();
  });
  $('period-options').addEventListener('click',event=>{const item=event.target.closest('[data-period]');if(item) setPeriod(item.dataset.period);});
  ['start-date','end-date'].forEach(id=>$(id).addEventListener('change',()=>{message($('form-message'));updatePending();}));
  $('resolution').addEventListener('click',event=>{
    const item=event.target.closest('[data-resolution]'); if(!item||!state.result) return;
    state.resolution=item.dataset.resolution; run({...applied(),resolution:state.resolution},true);
  });
  $('focus-meter').addEventListener('change',()=>{state.focus=Number($('focus-meter').value);renderResult();});
  $('trend-legend').addEventListener('click',event=>{
    const item=event.target.closest('[data-visibility]');if(!item)return;
    const meter=Number(item.dataset.visibility);
    if(state.visible.has(meter))state.visible.delete(meter);else state.visible.add(meter);
    pressed(item,state.visible.has(meter));
    renderTimeline().catch(error=>notice(error.message));
  });
  $('show-actual').addEventListener('change',()=>renderTimeline().catch(error=>notice(error.message)));
  $('fullscreen').addEventListener('click',async()=>{
    try { if(document.fullscreenElement) await document.exitFullscreen(); else await $('trend-panel').requestFullscreen(); }
    catch { notice('Fullscreen is unavailable in this browser.'); }
  });
  document.addEventListener('fullscreenchange',()=>{if(window.Plotly) requestAnimationFrame(()=>window.Plotly.Plots.resize($('trend-chart')));});
  $('export').addEventListener('click',()=>showExport($('export-menu').hidden));
  $('export-menu').addEventListener('click',async event=>{
    const item=event.target.closest('[data-export]');if(!item || $('export').disabled)return;
    const query=applied(), kind=item.dataset.export;
    showExport(false); notice('Preparing your download…');
    try {
      const response=await get(`/api/export/${kind}?${new URLSearchParams(query)}`);
      const filename=response.headers.get('Content-Disposition')?.match(/filename="?([^";]+)/i)?.[1] || `wattscope.${kind}`;
      const link=document.createElement('a');link.href=URL.createObjectURL(await response.blob());link.download=filename;link.click();
      setTimeout(()=>URL.revokeObjectURL(link.href),15000);notice('Download ready');
    } catch(error){notice(error.message);}
  });
  $('theme').addEventListener('click',()=>chooseTheme(document.documentElement.dataset.theme!=='dark'));
  $('reset').addEventListener('click',()=>reset(true));
  $('nav-toggle').addEventListener('click',event=>{
    const open=$('sidebar').classList.toggle('open');
    event.currentTarget.setAttribute('aria-expanded',String(open));
  });
  document.addEventListener('keydown',event=>{
    if(event.key==='Escape'){showExport(false);closeNavigation();}
  });
  document.addEventListener('click',event=>{
    if(!event.target.closest('.search-field')) hideSuggestions();
    if(!event.target.closest('.export-wrap')) showExport(false);
    if(!event.target.closest('#sidebar, #nav-toggle')) closeNavigation();
    const info=event.target.closest('[data-info]');
    if(info) openInfo(info);
    const download=event.target.closest('[data-chart-download]');
    if(download) downloadChart(download.dataset.chartDownload);
  });
  all('.sidebar nav a').forEach(link=>link.addEventListener('click',()=>{active(link.hash.slice(1));closeNavigation();}));
  let scheduled=false;
  window.addEventListener('scroll',()=>{
    if(scheduled) return; scheduled=true;
    requestAnimationFrame(()=>{
      const sections=['overview','explorer','predictions','performance','about'];
      const selected=sections.filter(id=>$(id).getBoundingClientRect().top<126).at(-1)||'overview';
      active(selected); scheduled=false;
    });
  },{passive:true});
}
function closeNavigation() {
  $('sidebar').classList.remove('open'); $('nav-toggle').setAttribute('aria-expanded','false');
}
function active(section) {
  all('.sidebar nav a').forEach(link=>{
    if(link.hash===`#${section}`){link.setAttribute('aria-current','location');$('current-section').textContent=link.textContent.trim();}
    else link.removeAttribute('aria-current');
  });
}
function openInfo(trigger) {
  const dialog=$('explanation');
  const [title,body]=definitions[trigger.dataset.info];
  $('info-title').textContent=title; $('info-body').textContent=body;
  dialog.showModal();
  const origin=trigger.getBoundingClientRect();
  const x=Math.max(8, Math.min(window.innerWidth-dialog.offsetWidth-8,origin.left));
  const below=origin.bottom+7;
  const y=below+dialog.offsetHeight<window.innerHeight-8?below:Math.max(8,origin.top-dialog.offsetHeight-7);
  dialog.style.left=`${x}px`;dialog.style.top=`${y}px`;
  $('info-close').focus();
}
async function downloadChart(chartId) {
  try {
    await plotly;
    const chart=$(chartId);
    const vars=getComputedStyle(document.documentElement);
    const background=vars.getPropertyValue('--panel').trim();
    await window.Plotly.relayout(chart,{paper_bgcolor:background});
    try {
      await window.Plotly.downloadImage(chart,{format:'png',filename:`wattscope-${state.result.model}-${state.result.building.id}-${chartId}`,scale:2});
      notice('Chart download ready');
    } finally { await window.Plotly.relayout(chart,{paper_bgcolor:'transparent'}); }
  } catch(error){notice(error.message);}
}

function reset(generate = false) {
  if(!state.catalog)return;
  state.filter=0; $('meter-filter').value='0';
  $('prediction-model').value='lightgbm';
  [$('start-date').value,$('end-date').value]=periods.both;
  $('show-actual').checked=false;
  state.resolution='weekly'; setPeriod('both');
  const row=state.catalog.buildings.find(b=>b.id===1232) || state.catalog.buildings[0];
  state.meters=new Set([row.meters[0]]); chooseBuilding(row);
  if(generate) run();
}

async function start() {
  bind();decorate();art($('blueprint'));
  let dark=false;
  try { dark=localStorage.getItem('wattscope-theme')==='dark'; } catch { /* optional persistence */ }
  chooseTheme(dark);
  try {
    state.catalog=await (await get('/api/catalog')).json();
    $('stat-buildings').textContent=fmt.format(state.catalog.buildings.length);
    $('stat-meters').textContent=fmt.format(Object.keys(state.catalog.meterTypes).length);
    $('stat-sites').textContent=fmt.format(state.catalog.sites);
    $('meter-filter').innerHTML=`<option value="0">All Education Buildings (${fmt.format(state.catalog.buildings.length)})</option>${[1,2,3,4].map(n=>`<option value="${n}">${n} ${n===1?'Meter':'Meters'} (${fmt.format(state.catalog.counts[n])})</option>`).join('')}`;
    $('meter-filter').disabled=false;$('browse').disabled=false;
    reset(true);
    showPerformance();
  } catch(error) {
    $('result-empty').innerHTML='<strong>Dataset unavailable</strong><p></p><button type="button" class="btn secondary">Reload dashboard</button>';
    one('p',$('result-empty')).textContent=error.message;
    one('button',$('result-empty')).onclick=()=>window.location.reload();
    $('predictions').setAttribute('aria-busy','false');
    message($('form-message'),error.message);
  }
}
start();
