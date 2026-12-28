"""Replay the saved LightGBM with chronological meter history."""
from dataclasses import dataclass
from functools import lru_cache
import json
import os
from pathlib import Path
from threading import Lock

import joblib
import numpy as np
import pandas as pd

from engine import (DATA_DIR, EDUCATION, FIRST, KEYS, LAST, MODEL_DIR, PROJECT,
                    archived_predictions, meter_readings, training_meter)

TREE_DIR = Path(os.getenv('WATTSCOPE_TREE_DIR', PROJECT / 'tree_results'))
HISTORY = ['lag_24h', 'lag_72h', 'lag_168h', 'rolling_mean_24h', 'rolling_std_24h', 'rolling_mean_168h']
WEEK = 168


def historical_seed(readings, index):
    seed = readings.reindex(index)
    missing = seed.isna()
    if missing.any():
        day_hour = readings.index.dayofweek * 24 + readings.index.hour
        same_week_hour = readings.groupby(day_hour).median()
        same_hour = readings.groupby(readings.index.hour).median()
        seed = seed.fillna(pd.Series(same_week_hour.reindex(index.dayofweek * 24 + index.hour).to_numpy(), index=index))
        seed = seed.fillna(pd.Series(same_hour.reindex(index.hour).to_numpy(), index=index))
        seed = seed.fillna(readings.median())
    return seed.to_numpy(dtype='float64'), int(missing.sum())


@dataclass
class MeterForecast:
    inputs: np.ndarray
    timestamps: pd.DatetimeIndex
    values: np.ndarray
    seed_filled: int
    completed: int = 0


class LightGBMForecast:
    def __init__(self):
        self.info = json.loads((TREE_DIR / 'tree_model_metadata.json').read_text(encoding='utf-8'))
        self.booster = joblib.load(TREE_DIR / 'lightgbm_model.pkl').booster_
        self.features = self.info['features']
        if self.booster.feature_name() != self.features or not set(HISTORY).issubset(self.features):
            raise ValueError('The checkpoint and saved LightGBM feature schema differ.')
        self.base_features = [name for name in self.features if name not in HISTORY]
        self.base_columns = [self.features.index(name) for name in self.base_features]
        self.history_columns = [self.features.index(name) for name in HISTORY]
        self.lock = Lock()

    @lru_cache(maxsize=32)
    def meter(self, building, meter):
        filters = [('building_id', '=', building), ('meter', '=', meter), ('primary_use', '=', EDUCATION)]
        readings = meter_readings(building, meter)
        seed_hours = pd.date_range(end=FIRST - pd.Timedelta(hours=1), periods=WEEK, freq='h')
        seed, filled = historical_seed(readings, seed_hours)
        if not np.isfinite(seed).all():
            raise ValueError('LightGBM needs recorded 2016 meter data to initialize this series.')
        columns = list(dict.fromkeys(KEYS + self.base_features))
        source = pd.read_parquet(DATA_DIR / 'test_merged.parquet', columns=columns, filters=filters)
        source = source.sort_values('timestamp')
        times = pd.DatetimeIndex(source.timestamp)
        if not times.equals(pd.date_range(FIRST, LAST, freq='h').as_unit(times.unit)):
            raise ValueError('The 2017–2018 LightGBM inputs for this meter must form a complete hourly series.')
        features = np.zeros((len(source), len(self.features)), dtype='float64')
        features[:, self.base_columns] = source[self.base_features].to_numpy(dtype='float64')
        values = np.empty(WEEK + len(source), dtype='float64')
        values[:WEEK] = seed
        return MeterForecast(features, times, values, filled)

    def predict(self, building, meters, start, end):
        predictions, seed_filled = {}, {}
        with self.lock:
            for meter in meters:
                forecast = self.meter(building, meter)
                first = forecast.timestamps.searchsorted(start, side='left')
                stop = forecast.timestamps.searchsorted(end, side='right')
                for hour in range(forecast.completed, stop):
                    position = WEEK + hour
                    readings = forecast.values[position - WEEK:position]
                    recent = readings[-24:]
                    # The notebook stores the lag and rolling inputs as float32.
                    features = np.array([recent[0], readings[-72], readings[0], recent.mean(),
                                         recent.std(ddof=1), readings.mean()], dtype='float32')
                    row = forecast.inputs[hour:hour + 1]
                    row[0, self.history_columns] = features
                    log_prediction = self.booster.predict(row, num_threads=1)[0]
                    value = np.expm1(max(log_prediction, 0.0))
                    if not np.isfinite(value):
                        raise ValueError('LightGBM returned an invalid prediction.')
                    forecast.values[position] = value
                    forecast.completed = hour + 1
                predictions[meter] = pd.Series(forecast.values[WEEK + first:WEEK + stop].copy(),
                                               index=forecast.timestamps[first:stop], name='prediction')
                seed_filled[meter] = forecast.seed_filled
        return predictions, seed_filled

    @lru_cache(maxsize=32)
    def meter_predictions_2016(self, building, meter):
        frame = training_meter(building, meter, [*self.base_features, 'meter_reading']).set_index('timestamp')
        if frame.empty:
            return pd.Series(index=frame.index, dtype='float64', name='prediction')
        observed = frame.meter_reading.asfreq('h')
        past = observed.shift(1)
        history = pd.DataFrame({
            'lag_24h': observed.shift(24), 'lag_72h': observed.shift(72), 'lag_168h': observed.shift(168),
            'rolling_mean_24h': past.rolling(24).mean(), 'rolling_std_24h': past.rolling(24).std(),
            'rolling_mean_168h': past.rolling(168).mean(),
        }).reindex(frame.index).astype('float32')
        eligible = frame.join(history).dropna(subset=['meter_reading', *self.info['required_history']])
        archive = archived_predictions(TREE_DIR / 'tree_model_holdout_predictions.parquet', 'lightgbm_prediction', building, meter, eligible.index)
        remaining = eligible.loc[~eligible.index.isin(archive.index), self.features]
        if remaining.empty:
            return archive
        logs = self.booster.predict(remaining, num_threads=1)
        values = np.expm1(np.maximum(logs, 0.0))
        if not np.isfinite(values).all():
            raise ValueError('LightGBM returned an invalid prediction.')
        generated = pd.Series(values, index=remaining.index, name='prediction')
        return pd.concat([generated, archive]).sort_index()

    def predict_2016(self, building, meters, start, end):
        with self.lock:
            return {meter: self.meter_predictions_2016(building, meter).loc[start:end] for meter in meters}

    @lru_cache(maxsize=1)
    def performance(self):
        scores = pd.read_csv(TREE_DIR / 'tree_model_metrics.csv').set_index('model').loc['LightGBM']
        by_meter = pd.read_csv(TREE_DIR / 'tree_model_meter_metrics.csv')
        selected = by_meter.loc[by_meter.model.eq('LightGBM'), ['type', 'observations', 'RMSLE']]
        matched = pd.read_csv(MODEL_DIR / 'matched_holdout.csv').set_index('model')
        return {
            'rmsle': float(scores.RMSLE), 'mae': float(scores.MAE), 'rmse': float(scores.RMSE),
            'rows': int(scores.observations), 'cv': float(scores.cv_mean_RMSLE),
            'perMeter': selected.rename(columns={'type': 'meter'}).to_dict(orient='records'),
            'matched': {
                'rows': int(matched.loc['LightGBM', 'observations']),
                'lightgbm': float(matched.loc['LightGBM', 'matched_RMSLE']),
                'lstm': float(matched.loc['LSTM', 'matched_RMSLE']),
            },
        }
