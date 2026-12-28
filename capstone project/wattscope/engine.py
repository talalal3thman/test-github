"""Read the capstone's processed panel and replay its frozen exogenous LSTM."""
import __main__
import json
import os
from contextlib import ExitStack
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from unittest.mock import patch

import joblib
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import torch
from torch import nn

from lstm_features import cycle_names, cyclical_encoding, valid_precipitation

PROJECT = Path(__file__).resolve().parent.parent
MODEL_DIR = Path(os.getenv('WATTSCOPE_MODEL_DIR', PROJECT / 'lstm_results'))
DATA_DIR = Path(os.getenv('WATTSCOPE_DATA_DIR', PROJECT / 'merged_data'))
CACHE_DIR = Path(os.getenv('WATTSCOPE_CACHE_DIR', Path(__file__).resolve().parent / '.cache'))
RAW_METADATA = Path(os.getenv('WATTSCOPE_BUILDINGS', Path.home() / 'iCloudDrive/GA/ashare-energy-prediction-dataset/building_metadata.csv'))
FIRST_2016 = pd.Timestamp('2016-01-01')
HOLDOUT_START = pd.Timestamp('2016-11-01')
FIRST = pd.Timestamp('2017-01-01')
LAST_2016 = FIRST - pd.Timedelta(hours=1)
LAST = pd.Timestamp('2018-12-31 23:00:00')
METERS = {0: 'Electricity', 1: 'Chilled Water', 2: 'Steam', 3: 'Hot Water'}
KEYS = ['building_id', 'meter', 'timestamp']
STATIC = ['building_id', 'site_id', 'primary_use', 'square_feet']
EDUCATION = 'Education'
PANEL_VERSION = 2


def meter_unit(site, meter):
    if meter == 0:
        return 'kBTU' if site == 0 else 'kWh'
    return 'kWh-equivalent'


def training_meter(building, meter, columns):
    return pd.read_parquet(
        DATA_DIR / 'train_merged.parquet', columns=list(dict.fromkeys(['timestamp', *columns])),
        filters=[('building_id', '=', building), ('meter', '=', meter), ('primary_use', '=', EDUCATION)],
    ).sort_values('timestamp')


@lru_cache(maxsize=64)
def meter_readings(building, meter):
    return training_meter(building, meter, ['meter_reading']).set_index('timestamp').meter_reading.dropna()


def archived_predictions(path, column, building, meter, eligible):
    hours = eligible[eligible >= HOLDOUT_START]
    if hours.empty or not path.is_file():
        return pd.Series(index=hours[:0], dtype='float64', name='prediction')
    saved = pd.read_parquet(path, columns=['timestamp', column], filters=[
        ('building_id', '=', building), ('meter', '=', meter), ('timestamp', '>=', HOLDOUT_START),
    ]).set_index('timestamp')[column]
    return saved.reindex(hours).dropna().astype('float64').rename('prediction')


class EnergyLSTM(nn.Module):
    def __init__(self, width, building_count, config):
        super().__init__()
        self.memory = nn.LSTM(width, config['hidden'], config['layers'], batch_first=True)
        self.identity = nn.Embedding(building_count + 1, config['embedding'], padding_idx=0)
        self.head = nn.Sequential(
            nn.Linear(config['hidden'] + config['embedding'], config['dense']),
            nn.ReLU(), nn.Dropout(config['dropout']), nn.Linear(config['dense'], 1), nn.Softplus(),
        )

    def forward(self, features, building_ids):
        _, (hidden, _) = self.memory(features)
        combined = torch.cat([hidden[-1], self.identity(building_ids)], dim=1)
        return self.head(combined).squeeze(-1)


class EnergyModel:
    def __init__(self):
        self.info = json.loads((MODEL_DIR / 'model.json').read_text(encoding='utf-8'))
        self.config = self.info['config']
        self.inputs = self.info['input_columns']
        self.building_codes = self.info['building_codes']
        # The notebook serialized three callbacks by their __main__ names.
        with ExitStack() as names:
            for callback in (cycle_names, cyclical_encoding, valid_precipitation):
                names.enter_context(patch.object(__main__, callback.__name__, callback, create=True))
            self.pipeline = joblib.load(MODEL_DIR / 'preprocessing.joblib')
        if self.pipeline.get_feature_names_out().tolist() != self.info['features']:
            raise ValueError('Saved pipeline and model feature orders differ.')
        default_device = 'cuda' if torch.cuda.is_available() else 'cpu'
        self.device = torch.device(os.getenv('WATTSCOPE_DEVICE', default_device))
        self.network = EnergyLSTM(len(self.info['features']), len(self.building_codes), self.config)
        self.network.load_state_dict(torch.load(MODEL_DIR / 'weights.pt', map_location='cpu', weights_only=True))
        self.network.to(self.device).eval()
        torch.set_num_threads(max(1, int(os.getenv('WATTSCOPE_THREADS', '4'))))
        self.lock = Lock()

    @torch.inference_mode()
    def predict(self, building, frame, endpoints):
        if not len(endpoints):
            return np.empty(0, dtype='float64')
        ordered = frame.loc[:, self.inputs]
        features = self.pipeline.transform(ordered).astype('float32', copy=False)
        if not np.isfinite(features).all():
            raise ValueError('The saved pipeline returned invalid features.')
        offsets = np.arange(1 - self.config['length'], 1)
        code = self.building_codes.get(str(building), self.info['unknown_building'])
        predictions = []
        width = self.config['batch']
        for begin in range(0, len(endpoints), width):
            batch = endpoints[begin:begin + width]
            size = len(batch)
            # Use the notebook's full CUDA batch shape even for a short final batch.
            if self.device.type == 'cuda' and size < width:
                batch = np.pad(batch, (0, width - size), mode='edge')
            sequence = torch.from_numpy(features[batch[:, None] + offsets]).to(self.device)
            codes = torch.full((len(batch),), code, dtype=torch.long, device=self.device)
            if self.device.type == 'cuda':
                with torch.backends.cudnn.flags(enabled=True, allow_tf32=True):
                    logs = self.network(sequence, codes)
            else:
                logs = self.network(sequence, codes)
            predictions.append(logs[:size].cpu().numpy())
        values = np.expm1(np.concatenate(predictions).astype('float64')).clip(min=0)
        if not np.isfinite(values).all():
            raise ValueError('The model returned invalid predictions.')
        return values


class Panel:
    """Index observed panel keys and the shared site-hour features for fast inference."""

    def __init__(self):
        self.model = EnergyModel()
        self.length = self.model.config['length']
        self.first_context = FIRST - pd.Timedelta(hours=self.length - 1)
        self.hours = pd.date_range(self.first_context, LAST, freq='h')
        self.on_test = self.hours >= FIRST
        self.train_file = DATA_DIR / 'train_merged.parquet'
        self.test_file = DATA_DIR / 'test_merged.parquet'
        self.site_features = [name for name in self.model.inputs if name not in ('meter', 'square_feet')]
        self.source_files = [self.train_file, self.test_file, MODEL_DIR / 'model.json']
        self.signature = [[str(p.resolve()), p.stat().st_size, p.stat().st_mtime_ns] for p in self.source_files]
        cache_key = sha256(json.dumps(self.signature).encode()).hexdigest()[:16]
        self.cache = CACHE_DIR / f'panel-{cache_key}'
        self.index_path = self.cache / 'panel.json'
        self.coverage_path = self.cache / 'coverage.npy'
        self.weather_path = self.cache / 'site_hours.parquet'
        try:
            catalog = json.loads(self.index_path.read_text(encoding='utf-8'))
            if catalog['source'] != self.signature or catalog['version'] != PANEL_VERSION:
                raise ValueError('Source changed')
            self.coverage = np.load(self.coverage_path, allow_pickle=False)
            self.site_hours = pd.read_parquet(self.weather_path)
        except (OSError, ValueError, KeyError):
            catalog = self.build_index()
        self.buildings = {row['id']: row for row in catalog['buildings']}
        if RAW_METADATA.is_file():
            raw = pd.read_csv(RAW_METADATA).set_index('building_id')
            for row in self.buildings.values():
                if row['id'] not in raw.index:
                    continue
                record = raw.loc[row['id']]
                for key, col in [('year', 'year_built'), ('floors', 'floor_count')]:
                    row[key] = int(record[col]) if pd.notna(record[col]) else None
        self.counts = {count: sum(len(b['meters']) == count for b in self.buildings.values()) for count in range(1, 5)}
        self.site_hours = self.site_hours.set_index(['site_id', 'timestamp']).sort_index()
        self.test_rows = catalog['test_rows']

    def build_index(self):
        columns = list(dict.fromkeys(KEYS + STATIC + self.model.inputs))
        width = len(self.hours)
        # The source schema uses 16-bit building IDs and four meter codes.
        coverage = np.zeros((max(map(int, self.model.building_codes)) + 1, len(METERS), width), dtype=bool)
        profiles, site_parts = [], []
        test_rows = 0
        for is_test, path in ((False, self.train_file), (True, self.test_file)):
            parquet = pq.ParquetFile(path)
            for chunk in parquet.iter_batches(columns=columns, batch_size=500_000):
                frame = chunk.to_pandas()
                frame = frame.loc[frame.primary_use.eq(EDUCATION)]
                if not is_test:
                    frame = frame.loc[frame.timestamp >= self.first_context]
                if frame.empty:
                    continue
                timestamps = self.hours.get_indexer(frame.timestamp)
                buildings = frame.building_id.to_numpy(dtype='int64')
                meters = frame.meter.to_numpy(dtype='int64')
                if (timestamps < 0).any() or (buildings < 0).any() or (buildings >= coverage.shape[0]).any() or not np.isin(meters, list(METERS)).all():
                    raise ValueError('A panel row has an invalid building, meter or hour.')
                if is_test and not self.on_test[timestamps].all():
                    raise ValueError('The test panel contains an out-of-period timestamp.')
                ids = (buildings * len(METERS) + meters) * width + timestamps
                if len(np.unique(ids)) != len(ids) or coverage.ravel()[ids].any():
                    raise ValueError('The source panel contains duplicate building, meter and hour keys.')
                coverage.ravel()[ids] = True
                if is_test:
                    profiles.append(frame[STATIC].drop_duplicates())
                    test_rows += len(frame)
                site_parts.append(frame[self.site_features].drop_duplicates())
        self.site_hours = pd.concat(site_parts, ignore_index=True).drop_duplicates()
        if self.site_hours.duplicated(['site_id', 'timestamp']).any():
            raise ValueError('Shared weather or calendar features disagree for the same site and hour.')
        lookup = pd.concat(profiles, ignore_index=True).drop_duplicates().sort_values('building_id')
        if lookup.building_id.duplicated().any():
            raise ValueError('Building metadata differs between test rows.')
        served = coverage[:, :, self.on_test].any(axis=2)
        catalog = {'version': PANEL_VERSION, 'source': self.signature, 'test_rows': test_rows, 'buildings': [
            {'id': int(row.building_id), 'site': int(row.site_id), 'use': str(row.primary_use),
             'area': int(row.square_feet), 'year': None, 'floors': None,
             'meters': np.flatnonzero(served[row.building_id]).tolist()}
            for row in lookup.itertuples(index=False)
        ]}
        self.coverage = np.packbits(coverage, axis=2)
        self.cache.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=self.cache) as temporary:
            pending = Path(temporary)
            np.save(pending / 'coverage.npy', self.coverage, allow_pickle=False)
            self.site_hours.to_parquet(pending / 'site_hours.parquet', index=False)
            (pending / 'panel.json').write_text(json.dumps(catalog), encoding='utf-8')
            for path in (self.coverage_path, self.weather_path, self.index_path):
                (pending / path.name).replace(path)
        return catalog

    @lru_cache(maxsize=64)
    def meter_predictions(self, building, meter):
        available = np.unpackbits(self.coverage[building, meter], count=len(self.hours)).astype(bool)
        complete = np.lib.stride_tricks.sliding_window_view(available, self.length).all(axis=1)
        endpoints = np.flatnonzero(complete) + self.length - 1
        row = self.buildings[building]
        frame = self.site_hours.loc[row['site']].reindex(self.hours).reset_index(names='timestamp')
        frame['site_id'] = np.int8(row['site'])
        frame['square_feet'] = np.int32(row['area'])
        frame['meter'] = np.int8(meter)
        # Only the rows in complete windows enter the saved pipeline. The first
        # test window may use the final 23 observed 2016 feature rows for context.
        needed = np.flatnonzero(available)
        packed_ends = np.searchsorted(needed, endpoints)
        values = self.model.predict(building, frame.iloc[needed], packed_ends)
        return pd.Series(values, index=self.hours[endpoints], name='prediction')

    def predict(self, building, meters, start, end):
        result = {}
        with self.model.lock:
            for meter in meters:
                result[meter] = self.meter_predictions(building, meter).loc[start:end]
        return result

    @lru_cache(maxsize=64)
    def meter_predictions_2016(self, building, meter):
        frame = training_meter(building, meter, [*self.model.inputs, 'meter_reading'])
        times = pd.DatetimeIndex(frame.timestamp)
        offset = self.length - 1
        endpoints = np.arange(offset, len(times))
        # The sorted meter rows are unique and on the hour, so the span also checks for gaps.
        complete = times[endpoints] - times[endpoints - offset] == pd.Timedelta(hours=offset)
        endpoints = endpoints[complete & frame.meter_reading.notna().to_numpy()[endpoints]]
        archive = archived_predictions(MODEL_DIR / 'holdout_predictions.parquet', 'prediction', building, meter, times[endpoints])
        endpoints = endpoints[~times[endpoints].isin(archive.index)]
        values = self.model.predict(building, frame, endpoints)
        generated = pd.Series(values, index=times[endpoints], name='prediction')
        return pd.concat([generated, archive]).sort_index()

    def predict_2016(self, building, meters, start, end):
        with self.model.lock:
            return {meter: self.meter_predictions_2016(building, meter).loc[start:end] for meter in meters}

    @lru_cache(maxsize=1)
    def performance(self):
        summary = pd.read_csv(MODEL_DIR / 'holdout_summary.csv').iloc[0]
        per_meter = pd.read_csv(MODEL_DIR / 'holdout_by_meter.csv')
        matched = pd.read_csv(MODEL_DIR / 'model_comparison.csv').set_index('model')
        holdout = pd.read_parquet(MODEL_DIR / 'holdout_predictions.parquet', columns=['meter_reading', 'prediction'])
        residual = holdout.meter_reading - holdout.prediction
        return {
            'period': ['2016-11-01', '2016-12-31'],
            'trainingPeriod': ['2016-01-01', '2016-10-31'],
            'rows': int(summary.evaluated), 'total': int(summary.total), 'coverage': float(summary.coverage_percent),
            'rmsle': float(summary.RMSLE), 'mae': float(residual.abs().mean()),
            'rmse': float(np.sqrt(np.square(residual).mean())),
            'r2': float(1 - np.square(residual).sum() / np.square(holdout.meter_reading - holdout.meter_reading.mean()).sum()),
            'cv': float(matched.loc[self.model.info['model'], 'mean_RMSLE']),
            'perMeter': per_meter.to_dict(orient='records'),
            'features': len(self.model.info['features']), 'window': self.length,
            'layers': self.model.config['layers'], 'hidden': self.model.config['hidden'],
        }
