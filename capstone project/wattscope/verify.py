"""Verify the live inference path against the original capstone artifacts."""
from io import BytesIO
from urllib.parse import urlencode

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from server import app, panel
from engine import EDUCATION, HOLDOUT_START, MODEL_DIR, RAW_METADATA, KEYS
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
        for model in ('lstm', 'lightgbm'):
            for year in (2017, 2018):
                for aggregation in ('daily', 'monthly'):
                    yearly = request(start=f'{year}-01-01', end=f'{year}-12-31', resolution=aggregation, meters='0', model=model).json
                    assert yearly['meters'][0]['count'] == 8760 and yearly['meters'][0]['yoy'] is None
                    assert not yearly['actualAvailable'] and yearly['holdoutStart'] is None
        tree_both = request(meters='0', model='lightgbm').json
        assert tree_both['meters'][0]['count'] == 17520 and not tree_both['actualAvailable']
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


def check_education_catalog(data):
    source = pd.read_parquet(data.test_file, columns=['building_id', 'meter', 'primary_use']).drop_duplicates()
    expected = source.loc[source.primary_use.eq(EDUCATION)].groupby('building_id').meter.agg(set).to_dict()
    historical = pd.read_parquet(data.train_file, columns=['building_id', 'meter', 'primary_use']).drop_duplicates()
    assert historical.loc[historical.primary_use.eq(EDUCATION)].groupby('building_id').meter.agg(set).to_dict() == expected
    with app.test_client() as client:
        buildings = client.get('/api/catalog').json['buildings']
        assert len(buildings) == len({row['id'] for row in buildings}) == 549
        assert all(row['use'] == EDUCATION for row in buildings)
        assert {row['id']: set(row['meters']) for row in buildings} == expected
        assert expected[1099] == {0, 2}
        if RAW_METADATA.is_file():
            metadata = pd.read_csv(RAW_METADATA)
            assert set(expected) == set(metadata.loc[metadata.primary_use.eq(EDUCATION), 'building_id'])
            excluded = metadata.loc[metadata.primary_use.ne(EDUCATION), 'building_id']
            query = dict(meters='all', start='2016-11-01', end='2016-11-01')
            for building in excluded:
                response = client.get('/api/predictions', query_string=query | {'building': building})
                assert response.status_code == 400 and 'Education catalog' in response.json['error']
            assert client.get('/api/export/csv', query_string=query | {'building': excluded.iloc[0]}).status_code == 400
    print('Verified 549 original Education IDs and all 959 meter pairs against the prediction datasets.')


def check_2016(data):
    building, meter = 1232, 0
    start, end = '2016-11-15', '2016-11-17'
    filters = [('building_id', '=', building), ('meter', '=', meter)]
    recorded = pd.read_parquet(data.train_file, columns=['timestamp', 'meter_reading'], filters=filters)
    readings = recorded.set_index('timestamp').meter_reading.sort_index()
    archives = {
        'lstm': (MODEL_DIR / 'holdout_predictions.parquet', 'prediction'),
        'lightgbm': (TREE_DIR / 'tree_model_holdout_predictions.parquet', 'lightgbm_prediction'),
    }
    with app.test_client() as client:
        assert client.get('/api/catalog').json['start'] == '2016-01-01'
        base = dict(building=building, meters=str(meter), start=start, end=end, resolution='hourly')

        def request(**changes):
            response = client.get(f'/api/predictions?{urlencode(base | changes)}')
            assert response.status_code == 200, response.json
            return response.json

        for model, (path, column) in archives.items():
            hourly = request(model=model)
            assert hourly['actualAvailable'] and hourly['holdoutStart'] == HOLDOUT_START.date().isoformat()
            result = hourly['meters'][0]
            measured = readings.loc[start:end]
            np.testing.assert_array_equal(result['actualTrend']['values'], measured)
            assert result['actualTrend']['hours'] == [1] * len(measured)
            archived = pd.read_parquet(path, columns=['timestamp', column], filters=filters)
            expected = archived.set_index('timestamp')[column].sort_index().loc[start:end]
            np.testing.assert_array_equal(result['trend']['values'], expected)
            weekly = request(model=model, resolution='weekly')['meters'][0]
            np.testing.assert_allclose(weekly['actualTrend']['values'], [measured.astype('float64').sum()])
            np.testing.assert_allclose(weekly['trend']['values'], [result['total']])

            first = request(model=model, start='2016-01-01', end='2016-01-01')['meters'][0]
            assert first['trend']['values'][0] is None and first['actualTrend']['values'][0] is not None
            annual = request(model=model, start='2016-01-01', end='2016-12-31')['meters'][0]
            timeline = pd.DatetimeIndex(pd.to_datetime(annual['trend']['starts']))
            values = pd.Series(annual['trend']['values'], index=timeline)
            assert len(values) == 8784 and values.loc['2016-02-29'].notna().any()
            pairs = readings.reindex(timeline).astype('float64').to_frame('actual').assign(predicted=values).dropna()
            for phase, mask in [('training', pairs.index < HOLDOUT_START), ('holdout', pairs.index >= HOLDOUT_START)]:
                paired = pairs.loc[mask]
                errors = annual['historicalErrors'][phase]
                residual = paired.predicted - paired.actual
                assert errors['hours'] == len(paired) > 0
                np.testing.assert_allclose(errors['mae'], residual.abs().mean())
                np.testing.assert_allclose(errors['rmse'], np.sqrt((residual ** 2).mean()))
                np.testing.assert_allclose(errors['rmsle'], np.sqrt(((np.log1p(paired.predicted) - np.log1p(paired.actual)) ** 2).mean()))

            boundary = request(model=model, start='2016-10-31', end='2016-11-06', resolution='weekly')['meters'][0]
            assert boundary['trend']['starts'] == ['2016-10-31T00:00', '2016-11-01T00:00']
            buckets = [pairs.actual.loc['2016-10-31'], pairs.actual.loc['2016-11-01':'2016-11-06']]
            assert boundary['trend']['hours'] == [len(bucket) for bucket in buckets]
            if buckets[0].empty:
                buckets[0] = readings.loc['2016-10-31'].astype('float64')
            assert boundary['actualTrend']['hours'] == [len(bucket) for bucket in buckets]
            np.testing.assert_allclose(boundary['actualTrend']['values'], [bucket.sum() for bucket in buckets])
            crossing = request(model=model, start='2016-12-31', end='2017-01-01')
            assert crossing['meters'][0]['count'] == 48 and not crossing['actualAvailable']
            assert 'actualTrend' not in crossing['meters'][0]
        timestamps = readings.index
        gaps = pd.date_range(timestamps[0], timestamps[-1], freq='h').difference(timestamps)
        assert len(gaps)
        gap = gaps[0]
        day = gap.date().isoformat()
        for model in archives:
            sample = request(model=model, start=day, end=day)['meters'][0]
            assert sample['actualTrend']['values'][gap.hour] is None
            assert sample['trend']['values'][gap.hour] is None
        after_gap = timestamps[timestamps.searchsorted(gap)]
        day = after_gap.date().isoformat()
        restarted = request(model='lstm', start=day, end=day)['meters'][0]
        assert restarted['actualTrend']['values'][after_gap.hour] is not None
        assert restarted['trend']['values'][after_gap.hour] is None
    print('Verified 2016 actuals, archive reuse, gaps, full-year coverage, split metrics and the holdout boundary for both models.')


if __name__ == '__main__':
    data = panel()
    check_archived_predictions(data)
    check_test_alignment(data)
    check_lightgbm(data)
    check_education_catalog(data)
    check_api(data)
    check_2016(data)
