"""Verify the live inference path against the original capstone artifacts."""
from io import BytesIO
from urllib.parse import urlencode

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from server import app, panel
from engine import MODEL_DIR, KEYS
from lightgbm_forecast import HISTORY, TREE_DIR, LightGBMForecast


def check_archived_predictions(data):
    buildings = [0, 7, 163, 403, 1099, 1232, 1258, 1298]
    archived = pd.read_parquet(MODEL_DIR / 'holdout_predictions.parquet', filters=[('building_id', 'in', buildings)])
    training = pd.read_parquet(data.train_file, filters=[('building_id', 'in', buildings)])
    max_error = 0.0
    samples = 0
    for (building, meter), actual in archived.groupby(['building_id', 'meter']):
        rows = training[(training.building_id == building) & (training.meter == meter)].sort_values('timestamp').reset_index(drop=True)
        subset = actual.sort_values('timestamp').iloc[np.linspace(0, len(actual) - 1, 64, dtype=int)]
        positions = pd.Index(rows.timestamp).get_indexer(subset.timestamp)
        predictions = data.model.predict(int(building), rows, positions)
        expected = subset.prediction.to_numpy()
        actual_log, expected_log = np.log1p(predictions), np.log1p(expected)
        # The original CUDA notebook used TF32. Full-precision CPU kernels can
        # differ slightly, so compare both paths on the model's output scale.
        tolerance = 2e-5 if data.model.device.type == 'cuda' else .005
        np.testing.assert_allclose(actual_log, expected_log, rtol=0, atol=tolerance)
        max_error = max(max_error, float(np.abs(actual_log - expected_log).max()))
        samples += len(predictions)
    print(f'Replayed {samples} saved holdout predictions on {data.model.device}. Maximum log-scale difference {max_error:.6g}.')


def check_test_alignment(data):
    start, end = pd.Timestamp('2018-07-09'), pd.Timestamp('2018-07-11 23:00:00')
    ids = [0, 163, 1232]
    columns = list(dict.fromkeys(KEYS + data.model.inputs))
    raw = pd.read_parquet(data.test_file, columns=columns, filters=[
        ('building_id', 'in', ids), ('timestamp', '>=', start - pd.Timedelta(hours=23)),
        ('timestamp', '<=', end),
    ])
    for building in ids:
        choices = data.buildings[building]['meters']
        output = data.predict(building, choices, start, end)
        for meter, series in output.items():
            frame = raw[(raw.building_id == building) & (raw.meter == meter)].sort_values('timestamp')
            positions = np.flatnonzero(frame.timestamp >= start)
            source = data.model.predict(building, frame, positions)
            np.testing.assert_allclose(series.to_numpy(), source, rtol=1e-5, atol=2e-5)
            pd.testing.assert_index_equal(series.index.rename('timestamp'), pd.DatetimeIndex(frame.timestamp.iloc[positions]), check_exact=True)
    print('The compact panel matches predictions from the original test frames across all meter types.')


def check_lightgbm(data):
    predictor = LightGBMForecast()
    ids = [0, 7, 1099, 1232]
    archived = pd.read_parquet(TREE_DIR / 'tree_model_holdout_predictions.parquet', filters=[('building_id', 'in', ids)])
    source = pd.read_parquet(data.train_file, filters=[('building_id', 'in', ids)])
    samples = 0
    for (building, meter), rows in archived.groupby(['building_id', 'meter']):
        frame = source.loc[source.building_id.eq(building) & source.meter.eq(meter)].set_index('timestamp').sort_index()
        observed = frame.meter_reading.asfreq('h')
        past = observed.shift(1)
        # Independent reconstruction from the tree notebook and measured holdout history.
        history = pd.DataFrame(dict(zip(HISTORY, [observed.shift(24), observed.shift(72), observed.shift(168),
                                                  past.rolling(24).mean(), past.rolling(24).std(), past.rolling(168).mean()])))
        batch = rows.sort_values('timestamp').iloc[np.linspace(0, len(rows) - 1, 24, dtype=int)].set_index('timestamp')
        inputs = frame.loc[batch.index].join(history.loc[batch.index].astype('float32'))
        estimated = np.expm1(np.maximum(predictor.booster.predict(inputs[predictor.features], num_threads=1), 0))
        np.testing.assert_allclose(estimated, batch.lightgbm_prediction, rtol=1e-12, atol=1e-12)
        samples += len(batch)

    first = pd.Timestamp('2017-01-01')
    final = first + pd.Timedelta(hours=95)
    result, _ = predictor.predict(1232, [0], first + pd.Timedelta(hours=24), final)
    complete, _ = predictor.predict(1232, [0], first, final)
    pd.testing.assert_series_equal(result[0], complete[0].iloc[24:])
    training = source.loc[source.building_id.eq(1232) & source.meter.eq(0)].set_index('timestamp').sort_index()
    history_values = list(training.meter_reading.loc['2016-12-25':].to_numpy())
    assert len(history_values) == 168
    initial = pd.read_parquet(data.test_file, filters=[('building_id', '=', 1232), ('meter', '=', 0), ('timestamp', '<', first + pd.Timedelta(hours=3))]).sort_values('timestamp')
    for offset, (_, row) in enumerate(initial.iterrows()):
        prior = pd.Series(history_values[-168:])
        manual = row[predictor.base_features].to_dict() | dict(zip(HISTORY, np.float32([
            prior.iloc[-24], prior.iloc[-72], prior.iloc[0], prior.iloc[-24:].mean(),
            prior.iloc[-24:].std(), prior.mean(),
        ])))
        expected = np.expm1(max(predictor.booster.predict(pd.DataFrame([manual], columns=predictor.features), num_threads=1)[0], 0))
        np.testing.assert_allclose(complete[0].iloc[offset], expected, rtol=1e-12)
        history_values.append(expected)
    print(f'LightGBM matches {samples} saved one-hour holdout predictions and replays the first recursive test hours.')


def check_api(data):
    with app.test_client() as client:
        catalog = client.get('/api/catalog').json
        assert catalog['counts'] == {'1': 304, '2': 86, '3': 153, '4': 6}
        assert len(catalog['buildings']) == 549 and catalog['rows'] == 16801680
        base = dict(building=1232, meters='all', start='2017-01-01', end='2018-12-31', resolution='weekly')

        def request(path='/api/predictions', **changes):
            return client.get(f'{path}?{urlencode(base | changes)}')

        both = request().json
        assert len(both['meters']) == 4 and not both['actualAvailable']
        for meter in both['meters']:
            np.testing.assert_allclose(sum(meter['trend']['values']), meter['total'])
            assert meter['count'] == 17520 and meter['matchedHours'] == 8760
            assert meter['peak'] >= meter['low'] >= 0
            assert sum(meter['trend']['hours']) == meter['count']
        for year in (2017, 2018):
            for aggregation in ('daily','monthly'):
                yearly = request(start=f'{year}-01-01', end=f'{year}-12-31', resolution=aggregation, meters='0').json
                assert yearly['meters'][0]['count'] == 8760
                assert yearly['meters'][0]['yoy'] is None
        custom = request(building=0, meters='0', start='2017-01-02', end='2017-01-03', resolution='hourly').json['meters'][0]
        assert custom['count'] == 48 and len(custom['trend']['values']) == 48 and custom['unit'] == 'kBTU'
        no_context = []
        for row in data.buildings.values():
            for meter in row['meters']:
                start_window = np.unpackbits(data.coverage[row['id'],meter], count=data.length)
                if not start_window.all():
                    no_context.append((row['id'],meter))
        if no_context:
            missing_id, missing_meter = no_context[0]
            result = request(building=missing_id, meters=str(missing_meter), start='2017-01-01', end='2017-01-01', resolution='hourly').json['meters'][0]
            assert result['count'] < 24 and None in result['trend']['values']
        for invalid in [dict(building=99999), dict(meters='5'), dict(building=0,meters='2'), dict(start='2018-02-31'),dict(end='2019-01-01'),dict(start='2018-12-31',end='2018-01-01'),dict(resolution='yearly')]:
            assert request(**invalid).status_code == 400, invalid
        csv = pd.read_csv(BytesIO(request('/api/export/csv').data))
        assert csv['predicted_hours'].sum() == 4 * 17520 and set(csv.meter) == set(row['label'] for row in both['meters'])
        book = load_workbook(BytesIO(request('/api/export/xlsx').data), read_only=True)
        assert book.sheetnames == ['Predictions', 'About']
        for from_csv, from_xlsx in zip(csv['prediction'], list(book['Predictions'].values)[1:]):
            np.testing.assert_allclose(from_csv, from_xlsx[5])
        assert request('/api/export/pdf').data.startswith(b'%PDF-')
        score = client.get('/api/performance').json
        assert score['rows'] == 1364798 and score['lightgbm']['matched']['rows'] == 1350594
        assert score['lightgbm']['matched']['lightgbm'] < score['lightgbm']['matched']['lstm']
        query = dict(model='lightgbm', start='2017-01-01', end='2017-01-04', meters='0', resolution='hourly')
        tree = request(**query).json
        assert tree['model'] == 'lightgbm' and tree['meters'][0]['count'] == 96
        assert tree['meters'][0]['total'] != request(**(query | {'model': 'lstm'})).json['meters'][0]['total']
        output = request('/api/export/csv', **query)
        assert 'lightgbm' in output.headers['Content-Disposition']
        exported = pd.read_csv(BytesIO(output.data))
        assert exported['model'].eq('LightGBM').all()
        np.testing.assert_allclose(exported['prediction'], tree['meters'][0]['trend']['values'])
        assert request('/api/export/pdf', **query).data.startswith(b'%PDF-')
        assert request(model='unsupported').status_code == 400
        print('Catalog, periods, coverage, invalid inputs, KPIs, units, evaluation and three download formats verified.')


if __name__ == '__main__':
    data = panel()
    check_archived_predictions(data)
    check_test_alignment(data)
    check_lightgbm(data)
    check_api(data)
