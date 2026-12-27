# Hourly Energy Consumption Prediction for Educational Buildings

## Project Overview

This General Assembly data science capstone estimates hourly electricity, chilled water, steam, and hot water use for individual educational buildings. Campus loads vary with operating schedules, weather, building size, and equipment. Estimating each service separately helps facilities teams flag unusual consumption, plan operations, and use expected demand in budgeting and cost reviews.

The project compares XGBoost, LightGBM, and a long short-term memory network (LSTM). **LightGBM achieved the lowest holdout RMSLE, 0.5319 on 1,350,594 readings shared by all three models.** That result applies to hourly estimation with recent meter readings and target-hour weather available. The [final notebook](final_notebook.ipynb) documents the evaluation and model selection. The [capstone presentation](Presentation/Energy%20Consumption%20Prediction%20for%20Educational%20Buildings.pptx) summarizes the work for a general audience.

## Dataset Overview

The source is ASHRAE’s Great Energy Predictor III competition. The capstone filters the building catalog to `primary_use = Education` and retains the corresponding meter rows and site weather. Both panels cover **549 buildings, 15 sites, four meter types, and 959 building–meter series** at hourly frequency. Site 8 is outside this subset. [Kaggle data description](https://www.kaggle.com/competitions/ashrae-energy-prediction/data)

| Source files | Education subset | Fields and relationships |
| --- | --- | --- |
| `train.csv` | 8,165,504 measured rows, January–December 2016 | The `(building_id, meter, timestamp)` key identifies a reading. `meter_reading` is the target. |
| `test.csv` | 16,801,680 unlabelled rows, January 2017–December 2018 | Contains the same identifying fields plus Kaggle’s `row_id`. |
| `building_metadata.csv` | 549 buildings across 15 sites | Building use, floor area in ft², construction year, and floor count. Joins to meter rows on `building_id` and supplies `site_id`. |
| `weather_train.csv`, `weather_test.csv` | 130,989 and 259,723 filtered site-hours before reconstruction | Air temperature, dew point, cloud cover, precipitation, sea-level pressure, wind direction, and wind speed. Joins on `(site_id, timestamp)`. |

Meter codes `0`–`3` denote electricity, chilled water, steam, and hot water. The 2016 panel contains 4,597,256, 1,823,125, 1,136,519, and 608,604 readings for those services, respectively. The target is **energy recorded over one hour**, in source kWh or energy-equivalent units, with Site 0 electricity recorded in kBTU. Pooled errors in recorded units are numerical diagnostics across those scales. [Kaggle’s Site 0 unit clarification](https://www.kaggle.com/c/ashrae-energy-prediction/discussion/119261)

## Project Workflow

```mermaid
flowchart TD
    A["Kaggle meter, building, and weather CSVs"] --> B["Select Education buildings and audit keys, values, and gaps"]
    B --> C["Prepare metadata, meter calendars, and hourly site weather"]
    C --> D["Join tables and derive features"]
    D --> E["Split labelled 2016 data by time and apply log1p to the target"]
    E --> F["Build causal meter-history features for XGBoost and LightGBM"]
    E --> G["Fit encoders and scalers and build contiguous windows for the LSTM"]
    F --> H["Tune with expanding-window validation and refit on development data"]
    G --> H
    H --> I["Score November–December holdout and measure coverage"]
    I --> J["Compare matched rows, select LightGBM, and analyze errors and SHAP values"]
```

## Exploratory Data Analysis

- **Distribution.** The 2016 median was 106.75 in recorded units, with 790,418 measured zeros and a maximum of 21,904,700 on a steam meter. In the first LSTM training window, `log1p` reduced skewness from 45.53 to −0.33 and the share outside the IQR fences from 11.37% to 0.19%, while preserving zero readings. [Target statistics](lstm_results/target_statistics.csv)
- **Hourly gaps.** The training table contains 8,381 internal meter gaps covering 178,115 hours. Late starts and early stops were counted separately. Weather gaps occur on a different calendar, and 40,738 measured meter rows were linked to reconstructed weather hours. [Meter audit](train_2.ipynb) · [Integrity summary](lstm_results/data_integrity.csv)
- **Daily and seasonal patterns.** In 2016, excluding Site 0, median electricity use rose from 73.80 kWh at 04:00 to 129.70 kWh at weekday noon. The weekend noon median was 84.37 kWh. Across the same sites, median chilled water use rose from 47.51 in winter to 362.15 in summer, while steam fell from 478.85 to 95.32 in its recorded units. These summaries use the available readings for each service. [Capstone presentation](Presentation/Energy%20Consumption%20Prediction%20for%20Educational%20Buildings.pptx)
- **Weather and building characteristics.** At Site 14, median chilled water use was 1,641.41 at observed air temperatures of at least 25 °C and 318.15 below 10 °C. Steam showed the reverse pattern, with medians of 522.10 and 1,017.02. Across sites outside Site 0, the median of building-level electricity medians was 19.00 kWh for buildings under 50,000 ft² and 412.85 kWh for those at or above 150,000 ft². These descriptive comparisons also reflect differences in site and operating schedules. Construction year was missing for 40.62% of buildings and floor count for 68.67%. [Weather analysis](weather_2.ipynb) · [Building metadata analysis](building_meta.ipynb)

![Histograms and boxplots of original and log-transformed meter readings](lstm_results/figures/distribution_original.png)

*The plots use a sampled first-fold distribution. Skewness and outlier annotations describe all 3,724,516 readings in that training window.*

## Data Preprocessing and Feature Engineering

| Stage | Implementation |
| --- | --- |
| Validate and filter | Check unique building, site-hour, and building–meter–hour keys, timestamp alignment, and missing or nonfinite values. Retain measured zeros and extreme readings. Missing meter hours stay absent. |
| Fill metadata | Fill construction year with the Education median. Estimate floors using site and floor-area bands, falling back to the area-band and overall medians. Preserve the missing-floor flag. |
| Reconstruct weather | Rebuild each site’s hourly calendar, inserting 771 site-hours in 2016 and 3,077 in 2017–2018. Flag inserted rows and originally missing fields. Use site-specific interpolation and fills, recent wind history, and a donor-site pressure estimate for Site 5. |
| Join and derive | Use validated many-to-one left joins. Add calendar cycles, weekend and weekday business-hour flags, relative humidity, and absolute temperature distance from 21 °C. |
| Transform the target | Fit each model to `log1p(meter_reading)` and return nonnegative estimates in recorded units using `expm1`. |

Chronological splits reserve later targets for evaluation. Tree lags and rolling statistics use readings strictly before the target hour, and the LSTM fits its scalers, encoders, and building vocabulary on the training portion of each fold. The shared weather stage uses supplied target-hour weather, and some fills use interpolation, backward filling, or full-period medians. Those steps allow look-ahead in the weather inputs and limit the evaluation to retrospective hourly estimation.

## Modeling Approach

The tree models share **37 unscaled numeric inputs** covering building and meter attributes, calendar fields, weather and quality indicators, and six historical consumption features. Building, site, and meter codes enter as integers. History is indexed by exact hour within each building–meter series. Features include 24-, 72-, and 168-hour lags, the preceding 24-hour mean and sample standard deviation, and the preceding 168-hour mean. Eligibility requires the 24- and 168-hour lags and a complete prior day. The 72-hour lag and weekly mean may remain missing. [Tree modeling notebook](tree_based_models.ipynb) · [Saved tree configuration](tree_results/tree_model_metadata.json)

### XGBoost

XGBoost stacks depth-wise regression trees to capture nonlinear interactions among recent demand, weather, and schedules. `RandomizedSearchCV` tested two configurations on 5% of eligible development rows, using the three chronological tree folds. The selected 200-tree ensemble achieved **0.5697 holdout RMSLE**.

| Selected hyperparameter | Value |
| --- | ---: |
| `n_estimators` | 200 |
| `max_depth` | 4 |
| `learning_rate` | 0.05 |

### LightGBM

LightGBM uses histogram-based splits and grows the leaf that offers the largest loss reduction. This makes it a candidate for capturing interactions in a large tabular dataset. The fitted ensemble uses leaf-wise growth with no explicit depth cap. `RandomizedSearchCV` tested 15 configurations on 30% of eligible development rows. The 1,500-tree ensemble achieved **0.5319 holdout RMSLE**.

| Selected hyperparameter | Value |
| --- | ---: |
| `n_estimators` | 1,500 |
| `learning_rate` | 0.07 |
| `num_leaves` | 63 |
| `min_child_samples` | 100 |
| `reg_alpha` | 0.1 |

### Long Short-Term Memory (LSTM)

The LSTM learns from consecutive weather and calendar inputs without previous meter readings. Each window ends at the target hour and stays within one building and meter. The 39 channels include standardized air and dew temperatures, robust-scaled wind speed, log-transformed and standardized floor area and precipitation, one-hot site and meter categories, cyclical time and wind-direction features, and binary flags. Negative precipitation codes are set to missing and filled with the training median before transformation. The separate embedding represents building identity.

```mermaid
flowchart LR
    A["24 hours × 39 features"] --> B["Two LSTM layers, 128 units each"]
    B --> C["Final hidden state, 128 values"]
    D["Building ID"] --> E["Learned embedding, 16 values"]
    C --> F["Concatenate, 144 values"]
    E --> F
    F --> G["Dense 128, ReLU, dropout"]
    G --> H["Dense 1, Softplus"]
    H --> I["Log-scale estimate"]
    I --> J["expm1 → hourly reading"]
```

Optuna used ten TPE trials, median pruning, and up to eight epochs per trial on the first validation split. Candidate sequence lengths of 12, 24, and 48 hours shared endpoints eligible for all three. The baseline and selected model were then compared over three expanding folds. The final AdamW fit used log-scale MSE and one pass over 6,650,737 development sequences. It achieved **1.6308 holdout RMSLE**. [LSTM modeling notebook](modeling.ipynb) · [Saved LSTM configuration](lstm_results/model.json)

| Selected hyperparameter | Value |
| --- | ---: |
| Sequence length | 24 hours |
| Recurrent layers × hidden units | 2 × 128 |
| Dense width | 128 |
| Building embedding width | 16 |
| Head dropout | 0.0195155 |
| Learning rate | 0.00252127 |
| Batch size | 256 |
| Weight decay | 0.00000196343 |

## Validation and Evaluation

January–October 2016 was used for development and November–December 2016 was held out from fitting and tuning. Both workflows expanded training forward from January and used the same date boundaries across all meters within each fold.

| Workflow | Fold 1 validation | Fold 2 validation | Fold 3 validation |
| --- | --- | --- | --- |
| Trees, 30 days per fold | Aug 3–Sep 1 | Sep 2–Oct 1 | Oct 2–31 |
| LSTM, 45 days per fold | Jun 19–Aug 2 | Aug 3–Sep 16 | Sep 17–Oct 31 |

The trees selected hyperparameters by mean squared error on log readings and refitted on 6,479,422 eligible development rows. Their holdout evaluation used a fixed model with measured readings available through the previous hour, including earlier holdout readings. The LSTM used 98,304 training endpoints and 32,768 early-stopping endpoints per fold. It scored all eligible validation endpoints, including the stopping subset. The first LSTM fold also informed tuning. [Tree fold boundaries](tree_results/tree_model_metadata.json) · [LSTM fold boundaries](lstm_results/chronological_splits.csv)

**RMSLE** is the root mean square difference between `log1p(actual)` and `log1p(predicted)`. It accommodates zero loads and reduces the dominance of large readings across meter scales. **MAE** measures the mean absolute miss in recorded units, and **RMSE** gives large misses more weight. **Coverage** is the share of the 1,379,020 measured holdout rows with an eligible prediction.

## Model Performance and Comparison

| Optimized model | Mean CV RMSLE | Holdout RMSLE | MAE | RMSE | Coverage | Holdout rows | Matched RMSLE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| XGBoost | 0.5977 | 0.5697 | **691.83** | 94,282.16 | 97.94% | 1,350,594 | 0.5697 |
| **LightGBM** | 0.5527 | **0.5319** | 708.62 | **91,774.29** | 97.94% | 1,350,594 | **0.5319** |
| LSTM | 1.1623 | 1.6308 | 843.42 | 94,955.98 | **98.97%** | 1,364,798 | 1.6378 |

Holdout columns use each model’s eligible rows. The matched column scores all models on the 1,350,594 shared keys. Matching controls for row eligibility, while the models still differ in available meter history and validation schedules. LightGBM’s matched RMSLE was **6.6% lower** than XGBoost’s. XGBoost had the lowest MAE, and the LSTM covered 14,204 additional readings. [Tree metrics](tree_results/tree_model_metrics.csv) · [LSTM holdout summary](lstm_results/holdout_summary.csv) · [Matched scores](lstm_results/matched_holdout.csv)

![Final notebook comparison of holdout RMSLE, MAE, RMSE, and prediction coverage](figures/holdout_comparison.png)

*The saved final-notebook chart uses each model’s eligible holdout rows.*

| Model | CV reference RMSLE | Tuned CV RMSLE | Reduction | Reference |
| --- | ---: | ---: | ---: | --- |
| XGBoost | 0.7084 | 0.5977 | 15.63% | [First randomized trial](tree_results/xgboost_cv_results.csv) |
| LightGBM | 0.5551 | 0.5527 | 0.42% | [First randomized trial](tree_results/lightgbm_cv_results.csv) |
| LSTM | 1.2084 | 1.1623 | 3.82% | [Separately trained LSTM baseline](lstm_results/model_comparison.csv) |

The slide deck uses the first saved trial as each tree’s reference because separate baselines are unavailable for the current tree experiment. The final notebook also describes older tree scores from a different feature set and validation schedule. The table reports within-workflow CV reductions. Baseline-to-tuned holdout improvements are unavailable.

**Compute.** XGBoost’s search and final fit took 21.2 s and 71.7 s. LightGBM’s took 507.1 s and 54.8 s. The LSTM search took 92.9 s and its final GPU fit took 87.0 s. The runs used different search budgets, samples, thread settings, and hardware, so these timings describe the recorded experiments.

## Key Findings and Conclusion

- **LightGBM led when recent meter readings were available.** The six strongest inputs in the report’s TreeSHAP analysis all describe recent consumption, led by the prior 24-hour mean. Abrupt restarts remain difficult when prior readings are low or zero.
- **Error differed substantially by service.** LightGBM’s RMSLE ranged from 0.2153 for electricity to 1.0813 for hot water. Building 1099’s steam series contributed 99.956% of its squared error in recorded units and about 1.06% of squared log error. The official results retain the series. [Meter-level results](tree_results/tree_model_meter_metrics.csv)
- **The results support hourly benchmarking on the observed sites.** Expected profiles could help facilities teams investigate anomalies and plan energy use. Deployment performance with delayed feeds, new buildings, or future weather, as well as realized cost savings, remains unmeasured. WattScope demonstrates retrospective predictions on the unlabelled 2017–2018 panel. Its LightGBM replay uses predicted values as later history, so the measured-history holdout score does not validate that replay. [WattScope dashboard](wattscope/README.md)

## Future Improvements

- Compare all models with the same available inputs and scoring rows, including daily and weekly persistence baselines. Evaluate with separate stopping and scoring windows and comparable tuning budgets.
- Replay realistic forecast horizons with archived issue-time weather forecasts, past-only gap fills, and simulated meter delays or outages. Evaluate fallback predictions on rows currently excluded.
- Add verified academic calendars and occupancy proxies. Reserve complete buildings or sites and a later year for an independent evaluation.
- Audit extreme steam readings and unit conversions before using the models to set peak-demand alerts or estimate costs. Report error and coverage by meter and site.

## Technologies and Libraries

| Area | Stack |
| --- | --- |
| Research | Python 3.13, Jupyter/IPython, pandas, NumPy, PyArrow, joblib, and psutil |
| Modeling | scikit-learn, XGBoost, LightGBM, PyTorch, and Optuna |
| Analysis and visualization | Matplotlib, seaborn, missingno, and SHAP |
| WattScope | Flask, HTML, CSS, JavaScript, Plotly, and openpyxl |

## Repository Structure

```text
capstone project/
├── README.md
├── final_notebook.ipynb        # Technical report, verification, and interpretation
├── building_meta.ipynb         # Education metadata and static fills
├── train_2.ipynb               # Hourly meter audit and calendar features
├── weather_2.ipynb             # Weather reconstruction and feature engineering
├── tree_based_models.ipynb     # XGBoost and LightGBM training and evaluation
├── modeling.ipynb              # LSTM training and matched holdout comparison
├── merged_data/                # Local train/test Parquet caches, ignored by Git
├── tree_results/               # Tree checkpoints, CV, metrics, and predictions
├── lstm_results/               # LSTM checkpoint, preprocessing, metrics, and predictions
│   └── figures/                # Saved EDA and LSTM evaluation plots
├── figures/                    # Holdout comparison exported from the final notebook
├── Presentation/               # Capstone slide decks
└── wattscope/                  # Dashboard, app launcher, and integration verification
```

## Installation and Reproduction

Run commands from `capstone project/`. The report was executed with Python **3.13.5** and PyTorch **2.14.1+cu130**. Use the recorded library versions when loading the saved tree models and preprocessing pipeline. The report needs several GB of RAM. The original LSTM training used CUDA, and timing and numerical results can vary across devices. [PyTorch installation options](https://pytorch.org/get-started/locally/)

```powershell
py -3.13 -m venv wattscope/.venv
$python = '.\wattscope\.venv\Scripts\python.exe'
& $python -m pip install notebook psutil missingno
& $python -m pip install pandas==3.0.5 numpy==2.5.2 pyarrow==27.0.0 joblib==1.6.0 scikit-learn==1.9.1 matplotlib==3.11.1 seaborn==0.13.2
& $python -m pip install lightgbm==4.7.0 xgboost==3.4.1 torch==2.14.1 optuna==5.1.0 shap==0.54.1
& $python -m notebook
```

On macOS or Linux, use `python3.13` to create the environment and `wattscope/.venv/bin/python` to run the same modules. For GPU training, install the PyTorch build compatible with your platform and CUDA driver.

**Replay the saved results.** Put `train_merged.parquet` and `test_merged.parquet` in `merged_data/` using an existing local copy or the rebuild steps below. Keep the saved `tree_results/` and `lstm_results/` directories beside the notebooks and load artifacts from a trusted checkout. Open `final_notebook.ipynb`, restart the kernel, and run all cells. It recomputes metrics from saved predictions and checks the model configuration and matched rows without retraining.

**Rebuild from the original data.** Download and extract `building_metadata.csv`, `train.csv`, `test.csv`, `weather_train.csv`, and `weather_test.csv` from Kaggle. Keep the raw inputs and processed CSVs in separate directories. Use a working copy for training runs because they write results. The notebooks contain machine-specific paths. Point their `path` and `output_folder` variables to your own inputs and outputs. [Competition data download](https://www.kaggle.com/competitions/ashrae-energy-prediction/data)

1. Run `building_meta.ipynb`, `train_2.ipynb`, and `weather_2.ipynb`. The building and weather exports are enabled. Uncomment the final export cell in `train_2.ipynb` to write the processed meter tables. Use a common output directory for `buildings_processed.csv`, `train.csv`, `test.csv`, `weather_train_processed.csv`, and `weather_test_processed.csv`.
2. Run `tree_based_models.ipynb` with its input path set to that output directory. `retrain = False` replays the saved tree checkpoints. Set it to `True` in the working copy to regenerate the tree model files and holdout predictions. After the two merge cells, write the local Parquet caches from that kernel so the final report and dashboard can read them.

   ```python
   data_dir.mkdir(exist_ok=True)
   train_merged.sort_values(keys, ignore_index=True).to_parquet(data_dir / 'train_merged.parquet', index=False)
   test_merged.to_parquet(data_dir / 'test_merged.parquet', index=False)
   ```

3. Run `modeling.ipynb` using the same processed CSV directory to regenerate the LSTM artifacts. Its matched evaluation reads `tree_results/tree_model_holdout_predictions.parquet`, so the tree predictions must already be present.
4. Run `final_notebook.ipynb` with the merged caches and both result directories in place. Its links to earlier draft notebooks are historical. The execution steps above use the notebooks in this directory.

To launch the optional dashboard with the environment above, run `& $python -m pip install -r wattscope/requirements.txt`, then `& $python wattscope/app.py` and open the local URL it prints. [Dashboard inputs and settings](wattscope/README.md)

## Acknowledgments and References

- **Talal Al Othman**, General Assembly Data Science Bootcamp, DSBPT4. The tree notebook credits Shivalika for the history functions adapted to the hourly meter series.
- **ASHRAE and Kaggle** provided the competition data and benchmark. [Great Energy Predictor III](https://www.kaggle.com/competitions/ashrae-energy-prediction) · [Miller et al. (2020), competition overview and results](https://arxiv.org/abs/2007.06933) · [Related Building Data Genome Project 2 paper](https://pubmed.ncbi.nlm.nih.gov/33110076/)
- **Modeling references.** [XGBoost parameters](https://xgboost.readthedocs.io/en/stable/parameter.html) · [LightGBM growth algorithms](https://lightgbm.readthedocs.io/en/stable/Features.html) · [PyTorch LSTM](https://docs.pytorch.org/docs/stable/generated/torch.nn.LSTM.html) · [Optuna](https://optuna.readthedocs.io/en/stable/) · [TimeSeriesSplit](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)
