"""Callbacks from modeling.ipynb used by the frozen preprocessing pipeline."""
import numpy as np
import pandas as pd


def cyclical_encoding(X):

    periods = {
        'hour': 24,
        'day_of_week': 7,
        'day_of_year': np.where(
            X['timestamp'].dt.is_leap_year, 366, 365
        ),
        'wind_direction': 360
    }

    encoded = pd.DataFrame(index=X.index)

    for col, period in periods.items():

        values = X[col] - 1 if col == 'day_of_year' else X[col]

        encoded[f'{col}_sin'] = np.sin(2 * np.pi * values / period)
        encoded[f'{col}_cos'] = np.cos(2 * np.pi * values / period)

    return encoded


def cycle_names(transformer, input_features):
    return [
        f'{col}_{suffix}'
        for col in input_features if col != 'timestamp'
        for suffix in ['sin', 'cos']
    ]


def valid_precipitation(X):
    return X.where(X >= 0)
