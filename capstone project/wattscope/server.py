"""Serve the WattScope dashboard and its prediction API."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path
import re
from threading import Lock

from flask import Flask, jsonify, request, send_file, send_from_directory
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
import pandas as pd
from plotly import __file__ as plotly_file

from analytics import FREQUENCIES, MODEL_NAMES, report, bucket_series
from app import READY_RESPONSE
from engine import FIRST_2016, FIRST, LAST_2016, LAST, METERS, Panel, meter_readings, meter_unit
from lightgbm_forecast import LightGBMForecast

app = Flask(__name__)
PLOTLY = Path(plotly_file).parent / 'package_data' / 'plotly.min.js'
load_lock = Lock()


@lru_cache(maxsize=1)
def load_panel():
    return Panel()


@lru_cache(maxsize=1)
def load_lightgbm():
    return LightGBMForecast()


def panel():
    with load_lock:
        return load_panel()


@app.errorhandler(FileNotFoundError)
def missing_source(error):
    app.logger.error('Capstone input missing: %s', error)
    return jsonify(error='A required capstone file is missing. Check the data and model paths in the setup guide.'), 503


@app.errorhandler(500)
def internal_error(error):
    return jsonify(error='WattScope could not process the request. Check the server log for details.'), 500


@app.get('/api/health')
def health():
    return READY_RESPONSE, 200, {'Content-Type': 'text/plain; charset=utf-8'}


@app.get('/')
def home():
    return send_from_directory(app.static_folder, 'index.html')


@app.get('/assets/plotly.js')
def chart_library():
    return send_file(PLOTLY, mimetype='text/javascript', max_age=86400)


@app.get('/api/catalog')
def catalog():
    data = panel()
    return jsonify(buildings=list(data.buildings.values()), counts=data.counts, meterTypes=METERS,
                   start=FIRST_2016.date().isoformat(), end=LAST.date().isoformat(), rows=data.test_rows,
                   sites=len({row['site'] for row in data.buildings.values()}))


@app.get('/api/performance')
def performance():
    return jsonify(panel().performance() | {'lightgbm': lightgbm().performance()})


def lightgbm():
    with load_lock:
        return load_lightgbm()


def estimate(building, meters, start, end, model):
    predictor = lightgbm() if model == 'lightgbm' else panel()
    building_id = building['id']
    if end < FIRST:
        return predictor.predict_2016(building_id, meters, start, end), {}
    test_start = max(start, FIRST)
    if model == 'lightgbm':
        estimates, seed_filled = predictor.predict(building_id, meters, test_start, end)
    else:
        estimates, seed_filled = predictor.predict(building_id, meters, test_start, end), {}
    if start < FIRST:
        historical = predictor.predict_2016(building_id, meters, start, LAST_2016)
        estimates = {meter: pd.concat([historical[meter], estimates[meter]]) for meter in meters}
    return estimates, seed_filled


def selection(params):
    building_id = str(params.get('building', ''))
    if not re.fullmatch(r'[0-9]{1,5}', building_id):
        raise ValueError('Enter a numeric Building ID from the dataset.')
    data = panel()
    building = data.buildings.get(int(building_id))
    if building is None:
        raise ValueError(f'Building {building_id} is not in the Education catalog.')
    choices = str(params.get('meters', '')).split(',')
    if choices == ['all']:
        meters = building['meters']
    elif all(option in {'0', '1', '2', '3'} for option in choices):
        meters = sorted({int(option) for option in choices})
        if not set(meters).issubset(building['meters']):
            raise ValueError('Choose meters that are available for this building.')
    else:
        raise ValueError('Choose at least one available meter.')
    dates = [params.get(key) for key in ('start', 'end')]
    if not all(isinstance(value, str) and re.fullmatch(r'20[0-9]{2}-[0-9]{2}-[0-9]{2}', value) for value in dates):
        raise ValueError('Enter a valid start and end date.')
    start, end = map(pd.Timestamp, dates)
    end += pd.Timedelta(hours=23)
    if not FIRST_2016 <= start <= end <= LAST:
        raise ValueError('Choose an ordered date range between January 1, 2016 and December 31, 2018.')
    resolution = params.get('resolution', 'daily')
    if not isinstance(resolution, str) or resolution not in FREQUENCIES:
        raise ValueError('Choose Hourly, Daily, Weekly or Monthly resolution.')
    model = params.get('model', 'lstm')
    if model not in MODEL_NAMES:
        raise ValueError('Choose LightGBM or LSTM.')
    return building, meters, start, end, resolution, model


@app.get('/api/predictions')
def predictions():
    try:
        building, meters, start, end, resolution, model = selection(request.args)
        estimates, seed_filled = estimate(building, meters, start, end, model)
        actuals = {meter: meter_readings(building['id'], meter).loc[start:end] for meter in meters} if end <= LAST_2016 else {}
    except ValueError as error:
        return jsonify(error=str(error)), 400
    return jsonify(report(building, estimates, start, end, resolution, model, seed_filled, actuals))


def export_table(building, estimates, start, end, resolution, model):
    tables = []
    for meter, series in estimates.items():
        table = bucket_series(series, start, end, resolution)
        table.insert(0, 'building_id', building['id'])
        table.insert(1, 'meter', METERS[meter])
        table.insert(2, 'unit', meter_unit(building['site'], meter))
        table['hours_in_bucket'] = ((table.end - table.start) / pd.Timedelta(hours=1)).astype(int) + 1
        table['model'] = MODEL_NAMES[model]
        tables.append(table.rename(columns={'hours': 'predicted_hours', 'start': 'first_hour', 'end': 'last_hour'}))
    return pd.concat(tables, ignore_index=True)


def excel_file(table, summary):
    book = Workbook(write_only=True)
    sheet = book.create_sheet('Predictions')
    sheet.freeze_panes = 'D2'
    sheet.auto_filter.ref = f'A1:I{len(table) + 1}'
    for column, width in zip('ABCDEFGHI', [14, 18, 21, 22, 22, 20, 20, 20, 14]):
        sheet.column_dimensions[column].width = width
    from openpyxl.cell import WriteOnlyCell
    header = []
    for name in table.columns:
        cell = WriteOnlyCell(sheet, name)
        cell.font = Font(bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='105847')
        header.append(cell)
    sheet.append(header)
    for row in table.itertuples(index=False, name=None):
        sheet.append([None if pd.isna(value) else value for value in row])
    notes = book.create_sheet('About')
    notes.column_dimensions['A'].width = 124
    notes.append(['WattScope | Energy prediction report'])
    notes.append([f'Building {summary["building"]["id"]} | {summary["start"]} to {summary["end"]} | {summary["resolution"]} | {summary["modelLabel"]}'])
    notes.append(['Empty predictions mark time buckets with no eligible model input. Timestamps use the source dataset clock.'])
    for line in summary['limitations']:
        notes.append([line])
    buffer = BytesIO()
    book.save(buffer)
    buffer.seek(0)
    return buffer


@app.get('/api/export/<kind>')
def export(kind):
    if kind not in {'csv', 'xlsx', 'pdf'}:
        return jsonify(error='Choose CSV, Excel or PDF.'), 404
    try:
        building, meters, start, end, resolution, model = selection(request.args)
        estimates, seed_filled = estimate(building, meters, start, end, model)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    filename = f'wattscope-{model}-building-{building["id"]}-{start.date()}-{end.date()}-{resolution}.{kind}'
    if kind == 'pdf':
        from pdf_report import render_pdf
        data = render_pdf(report(building, estimates, start, end, resolution, model, seed_filled))
        return send_file(data, mimetype='application/pdf', as_attachment=True, download_name=filename)
    table = export_table(building, estimates, start, end, resolution, model)
    if kind == 'xlsx':
        buffer = excel_file(table, report(building, estimates, start, end, resolution, model, seed_filled))
        content_type = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    else:
        buffer = BytesIO(table.to_csv(index=False, date_format='%Y-%m-%dT%H:%M:%S').encode('utf-8-sig'))
        content_type = 'text/csv; charset=utf-8'
    return send_file(buffer, mimetype=content_type, as_attachment=True, download_name=filename)
