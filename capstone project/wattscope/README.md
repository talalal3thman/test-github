# WattScope

WattScope is a local dashboard for the Education subset of the ASHRAE energy prediction capstone. It runs the saved LightGBM and LSTM models against the actual 2017–2018 test panel. It includes 549 buildings, 959 building–meter series, and 16,801,680 test rows. Building 1232 electricity loads with LightGBM by default. The model selector also offers LSTM.

Choose **2016** or enter custom dates within 2016 to compare predictions with recorded meter readings. Both lines appear automatically. The chart marks the November 1 boundary between January–October in-sample results and the November–December holdout. Monthly, weekly, and daily comparisons use the same hours whenever a prediction is available in a bucket. Buckets without predictions show the available actual readings. The error table reports RMSLE, MAE, and RMSE for matched hourly readings in each period and uses the selected meter’s units for MAE and RMSE.

WattScope uses the saved hourly holdout predictions where available. It runs the frozen models for other eligible hours and leaves gaps where inputs or measurements are missing. LightGBM derives its historical consumption features from readings recorded before the prediction hour. Saved cross-validation scores are available in Model Performance. The project artifacts contain no per-hour cross-validation predictions.

## Start the dashboard

Open `wattscope/app.py` in VS Code and click **Run Python File** in the upper-right corner. Click the link printed in the terminal. On Windows, hold **Ctrl** while clicking the link, or paste it into a browser. WattScope keeps running in the background after you close the terminal.

`app.py` uses the existing project Python environment automatically. The usual address is [http://127.0.0.1:8000/](http://127.0.0.1:8000/). If the port is in use, follow the address printed by `app.py`. Rerunning the file reuses the running dashboard. The first visit builds the data index under `wattscope/.cache`.

For a fresh installation, create a Python 3.13 virtual environment named `.venv` in `wattscope` and install `requirements.txt` into it. Run `app.py` afterward. The frontend and chart library are served locally, and the dashboard supports CPU-only inference.

## Required project inputs

| Default location relative to `wattscope` | Files and purpose |
| --- | --- |
| `../merged_data` | `test_merged.parquet` for test keys and inputs. `train_merged.parquet` supplies 2016 model inputs and actual readings, plus the 2016 context for both models’ test predictions. These Parquet files are local project inputs and are ignored by Git. |
| `../lstm_results` | `weights.pt`, `preprocessing.joblib`, and `model.json` for inference. Evaluation reads `holdout_predictions.parquet`, `holdout_summary.csv`, `holdout_by_meter.csv`, and `model_comparison.csv`. |
| `../tree_results` | `lightgbm_model.pkl` and `tree_model_metadata.json`. The historical chart reads `tree_model_holdout_predictions.parquet` when available. Evaluation reads `tree_model_metrics.csv`, `tree_model_meter_metrics.csv`, and the model comparison in `../lstm_results/matched_holdout.csv`. |

Set `WATTSCOPE_DATA_DIR` and `WATTSCOPE_MODEL_DIR` to use a different copy of those directories. Set `WATTSCOPE_BUILDINGS` to point to the original `building_metadata.csv` for construction years and floor counts. The local default for original metadata is `~/iCloudDrive/GA/ashare-energy-prediction-dataset/building_metadata.csv`. When a raw value is unavailable, the dashboard leaves the field marked as unavailable instead of displaying a preprocessing fill. Optional settings include `WATTSCOPE_THREADS` for CPU inference threads and `WATTSCOPE_CACHE_DIR` for the derived panel index.

## Model and measurement

The weights and saved feature pipeline come from `modeling.ipynb`. WattScope binds the three notebook callbacks referenced by the saved pipeline, uses the original input and feature order, and runs the checkpoint in evaluation mode. Every forecast window contains 24 consecutive source hours, including the hour being estimated. It uses weather and other external inputs, with no consumption history entering the model. The initial windows may use 2016 feature context. Hours without a complete input window remain missing. The output returns to the source scale via `expm1`, clipped at zero. When CUDA is available, WattScope uses the notebook’s CUDA batch size and TF32 inference. Set `WATTSCOPE_DEVICE=cpu` to use the CPU explicitly. Predictions can differ slightly across numerical kernels.

The saved LightGBM checkpoint uses the exact feature order from `tree_model_metadata.json`. It starts with the final 168 hours of recorded 2016 meter history. Missing seed values use that meter’s measured 2016 median for the same hour of the week, then the same hour of the day, then its overall median. Each test hour uses 24-, 72-, and 168-hour lags, plus the previous 24-hour mean and sample standard deviation and the previous 168-hour mean. Each estimate becomes an input to later hours. Even when the user selects a later start date, the model runs the earlier hours first. The service caches that chronological replay per meter. The optional `WATTSCOPE_TREE_DIR` setting points to another copy of the tree artifacts.

The evaluation section uses the saved November–December 2016 holdout. LightGBM scored 0.5319 RMSLE and LSTM scored 1.6378 on the same 1,350,594 readings. LightGBM had access to earlier measured readings for that one-hour-ahead evaluation. The test period uses earlier estimates as history and has no measured readings for scoring. Both prediction paths are retrospective and use target-hour weather. MAE, RMSE, and R² describe mixed source scales. Electricity is in kWh except at Site 0 (kBTU). Thermal services retain their source kWh-equivalent values. Meter totals are kept separate.

The analytics sum hourly predictions inside each selected bucket and average complete days for the daily KPI. Weekly buckets start Monday. CSV and Excel use the selected granularity and include the predicted and possible hours for each bucket. PNG exports reflect the displayed chart and its meter visibility. PDF summaries include the selected meters, charts, insights, and limitations.

## Verify the integration

From the `capstone project` directory:

```powershell
& '.\.lstm-env\Scripts\python.exe' '.\wattscope\verify.py'
```

The verification script replays saved holdout rows for both models, independently checks the first recursive LightGBM test hours, and tests model selection, date aggregations, coverage, invalid input, KPI totals, units, and file downloads.

