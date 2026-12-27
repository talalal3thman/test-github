"""Summaries shared by the dashboard and its downloadable reports."""
import numpy as np
import pandas as pd

from engine import METERS, meter_unit

FREQUENCIES = {'hourly': 'h', 'daily': 'D', 'weekly': 'W-SUN', 'monthly': 'M'}
MODEL_NAMES = {'lstm': 'LSTM', 'lightgbm': 'LightGBM'}
RECURSIVE_NOTE = 'LightGBM starts from recorded 2016 meter history and feeds its earlier predictions into later hours.'
SEED_NOTE = 'Missing seed readings use 2016 medians for the same meter, matched by hour of the week when available.'
LIMITATIONS = (
    'Actual meter readings are unavailable for the 2017–2018 test data.',
    'Estimates use weather from the target hour and describe the historical test period.',
    'Each meter is reported separately. Site 0 electricity uses kBTU. Thermal meters use source kWh-equivalent units.',
)


def numeric(value):
    return float(value) if pd.notna(value) else None


def bucket_series(series, start, end, resolution):
    frequency = FREQUENCIES[resolution]
    periods = pd.period_range(start, end, freq=frequency)
    by_period = series.groupby(series.index.to_period(frequency))
    totals = by_period.sum().reindex(periods)
    counts = by_period.size().reindex(periods, fill_value=0)
    return pd.DataFrame({
        'start': periods.start_time.where(periods.start_time >= start, start),
        'end': periods.end_time.floor('h').where(periods.end_time.floor('h') <= end, end),
        'prediction': totals.to_numpy(), 'hours': counts.to_numpy(),
    })


def pct(after, before):
    return (after / before - 1) * 100 if pd.notna(before) and before > 0 and pd.notna(after) else None


def observation(change, subject, first, second):
    if abs(change) < .05:
        return f'Predicted {subject} consumption was about the same {first} and {second}.'
    direction = 'higher' if change > 0 else 'lower'
    return f'Predicted {subject} consumption was {abs(change):.1f}% {direction} {first} than {second}.'


def summarize_meter(series, building, meter, start, end, resolution):
    label = METERS[meter]
    unit = meter_unit(building['site'], meter)
    trend = bucket_series(series, start, end, resolution)
    daily_groups = series.groupby(series.index.normalize())
    full_days = daily_groups.sum()[daily_groups.size() == 24]
    weekday = full_days[full_days.index.dayofweek < 5].mean()
    weekend = full_days[full_days.index.dayofweek >= 5].mean()
    day_parts = series.groupby([series.index.dayofweek >= 5, series.index.hour]).mean()
    heat = series.groupby([series.index.dayofweek, series.index.hour]).mean()
    month = series.groupby([series.index.year, series.index.month]).sum()
    first_year = series[series.index.year == 2017].copy()
    first_year.index = first_year.index + pd.DateOffset(years=1)
    second_year = series[series.index.year == 2018]
    common = first_year.index.intersection(second_year.index)
    yoy = pct(second_year.loc[common].sum(), first_year.loc[common].sum()) if len(common) else None
    insights = []
    busiest_hour = series.groupby(series.index.hour).mean().idxmax() if len(series) else None
    if busiest_hour is not None:
        insights.append({'type': 'clock', 'title': 'Busiest hour on average', 'body': f'{label} has its highest average predicted use from {busiest_hour:02d}:00 to {(busiest_hour + 1) % 24:02d}:00.'})
    difference = pct(weekday, weekend)
    if difference is not None:
        insights.append({'type': 'calendar', 'title': 'Weekdays and weekends', 'body': observation(difference, label.lower(), 'on weekdays', 'on weekends') + ' This comparison uses complete days.'})
    if yoy is not None:
        insights.append({'type': 'trend', 'title': 'Year-over-year change', 'body': observation(yoy, label.lower(), 'in 2018', 'in 2017') + f' The comparison covers {len(common):,} matching hours in each year.'})
    peak_time = series.idxmax() if len(series) else None
    return {
        'id': meter, 'label': label, 'unit': unit,
        'count': len(series), 'expected': int((end - start) / pd.Timedelta(hours=1)) + 1,
        'total': numeric(series.sum()) if len(series) else None,
        'daily': numeric(full_days.mean()), 'fullDays': len(full_days),
        'peak': numeric(series.max()), 'low': numeric(series.min()),
        'peakTime': peak_time.isoformat() if peak_time is not None else None,
        'yoy': numeric(yoy), 'matchedHours': len(common),
        'trend': {
            'starts': trend.start.dt.strftime('%Y-%m-%dT%H:%M').tolist(),
            'ends': trend.end.dt.strftime('%Y-%m-%dT%H:%M').tolist(),
            'values': [numeric(v) for v in trend.prediction], 'hours': trend.hours.tolist(),
        },
        'months': {str(y): [numeric(month.get((y, m))) for m in range(1, 13)] for y in (2017, 2018)},
        'heatmap': [[numeric(heat.get((d, h))) for h in range(24)] for d in range(7)],
        'profile': {name: [numeric(day_parts.get((flag, h))) for h in range(24)] for name, flag in [('weekday', False), ('weekend', True)]},
        'insights': insights,
    }


def report(building, predictions, start, end, resolution, model, seed_filled):
    summaries = [summarize_meter(series, building, meter, start, end, resolution) for meter, series in predictions.items()]
    limitations = list(LIMITATIONS)
    for meter in summaries:
        meter['seedFilledHours'] = seed_filled.get(meter['id'], 0)
    if model == 'lightgbm':
        limitations.append(RECURSIVE_NOTE)
        filled = sum(seed_filled.values())
        if filled:
            limitations.append(f'{filled} initial meter-hours were missing. {SEED_NOTE}')
    return {
        'building': building, 'start': start.date().isoformat(), 'end': end.date().isoformat(),
        'resolution': resolution, 'model': model, 'modelLabel': MODEL_NAMES[model],
        'actualAvailable': False, 'limitations': limitations, 'meters': summaries,
    }

