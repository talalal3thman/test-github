# Time Series Module

## Overview

This Time Series module develops the skills needed to analyze observations indexed by time and produce defensible forecasts. You will work with datetime features, resampling and aggregation, trends and seasonality, autocorrelation, stationarity, ARIMA, and seasonal or exogenous forecasting models such as SARIMA and SARIMAX.

## Index

| Module | Summary |
|--------|---------|
| [**Datetime, EDA, and Handling**](./8.1%20intro-datetime-eda-handling/) | Parse dates, create time-based features, inspect trends, resample data, aggregate observations, and explore real datasets and exercises |
| [**Time Series Autocorrelations**](./8.2%20timeseries-autocorrelations/) | Use autocorrelation and partial autocorrelation to identify temporal dependence, trend, and possible seasonal structure |
| [**ARIMA**](./8.3%20ARIMA/) | Build and interpret ARIMA models, use differencing to address non-stationarity, and evaluate forecasts with an applied exercise |
| [**Advanced Time Series: SARIMA and SARIMAX**](./8.4%20Advanced-Time-Series-SARIMAX/) | Model seasonal patterns and external predictors with SARIMA and SARIMAX across several forecasting datasets |

## Resources

- **[pandas time series documentation](https://pandas.pydata.org/docs/user_guide/timeseries.html)** — Datetime parsing, indexing, resampling, and time-based operations
- **[statsmodels time series analysis](https://www.statsmodels.org/stable/tsa.html)** — ARIMA-family models, diagnostics, and forecasting tools
- **[Forecasting: Principles and Practice](https://otexts.com/fpp3/)** — Accessible reference for decomposition, forecasting, and evaluation

## Tips

- **Parse dates at ingestion** — convert the time column once and make it the index when appropriate
- **Plot the series before modeling** — look for trend, seasonality, level changes, missing periods, and unusual observations
- **Respect chronological order** — use earlier observations for training and later observations for validation and testing
- **Check stationarity deliberately** — inspect plots and autocorrelations, and use differencing only when it is justified
- **Use seasonal periods that match the data** — confirm the frequency rather than assuming that every series is monthly or quarterly
- **Compare against simple baselines** — naive and seasonal-naive forecasts provide an important reference for model value
- **Keep transformations reversible** — record differencing, scaling, and log transformations so forecasts can be returned to the original units

## Caution

- **Do not randomly shuffle time series data** — future information must not enter the training set
- **Avoid leakage from rolling features** — rolling statistics and lag features must use only information available at prediction time
- **Missing timestamps are not the same as missing values** — inspect the time index for gaps before choosing an imputation method
- **Do not over-difference** — excessive differencing can remove meaningful structure and make forecasts unstable
- **Check residuals after fitting** — remaining autocorrelation or changing variance suggests the model has not captured all important structure
- **Treat exogenous inputs as forecast requirements** — SARIMAX predictions need future values, or a defensible forecast, for external variables