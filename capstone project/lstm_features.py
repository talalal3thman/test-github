"""Stateless encoders for the Education LSTM. No changes to the source frame."""
import numpy as np


def reported_values(frame):
    """Mask prefilled values before fitting a scaler. Columns come in two blocks."""
    width = frame.shape[1] // 2
    values = frame.iloc[:, :width].to_numpy(dtype=np.float32)
    reported = frame.iloc[:, width:].to_numpy() == 0
    # Negative precipitation codes are outside the log1p input domain.
    if 'precip_depth_1_hr' in frame:
        reported = reported & (values >= 0)
    return np.where(reported, values, np.nan)


def reported_names(transformer, columns):
    return columns[:len(columns)//2]


def cycles(frame):
    """Encode the phase of each cycle, suppressing unreported directions."""
    days = np.where(frame['timestamp'].dt.is_leap_year, 366, 365)
    phase = np.column_stack([
        frame['hour'] / 24,
        frame['day_of_week'] / 7,
        (frame['day_of_year'] - 1) / days,
        frame['wind_direction'] / 360,
    ])
    radians = (2 * np.pi * phase).astype('float32')
    encoded = np.column_stack([np.sin(radians), np.cos(radians)])
    encoded[frame['wind_direction_was_missing'].astype(bool), 3::4] = 0
    return encoded


def cycle_names(transformer, columns):
    return np.array([f'{name}_{fn}' for fn in ('sin', 'cos') for name in columns[:4]])

