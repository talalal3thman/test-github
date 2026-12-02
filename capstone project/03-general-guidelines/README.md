## __Data Science: Capstone Final Deliverable__ 

## Overview

Your capstone is the culmination of work from Lightning Talk #1 (topic selection) and Lightning Talk #2 (cleaning, in-depth EDA, and modeling plan). You will deliver a complete, reproducible analysis on **one** approved topic: build and compare **three models**, document your process, and present your findings to an audience.

This deliverable demonstrates that you can frame a real-world problem, prepare data, explore it rigorously, engineer features, train and evaluate multiple models, and recommend the best approach with clear justification.

__Goal__: Submit a complete Jupyter notebook (your technical report), and a presentation slide deck that document your end-to-end capstone project.


### REQUIREMENTS

1. Continue on the **one topic** you selected and developed in Lightning Talk #2.

2. Build **at least three models**, and spend time  to **improve each of** them using **Gridsearch and other model improvement techniques**.    
    - Compare your best versions of the model for your topic. Document the process and your steps for improvement.

3. Use appropriate evaluation metrics for your problem type (regression vs classification vs clustering).

### Note

- ___Your notebook (technical report) and slides should tell a consistent story — same problem, data, models, and conclusions.___
- Code in your Jupyter notebook should be **well-commented** so reviewers can follow your reasoning without guessing.

## Deliverable Format & Submission

Submit the following on **Google Classroom** by **27th of December 2026 (Sunday) @ 5:00 pm**:

1. **Complete Jupyter notebook (Technical report)** (with markdowns and comments)
2. **Presentation slide deck**

---

### 1. Jupyter Notebook (Complete, with Comments)

Your notebook should be fully executed (or runnable end-to-end) and include clear comments explaining **what** each section does and **why** you made key decisions.

Your notebook should include:

- **Capstone project title, your name and cohort** (DSB >>**Cohort Ref.**<<)
- **Introduction**:
    - Brief overview of your data and context
- **Problem Definition**:
    - Clearly define the problem statement
    - Define the project objectives
    - Identify the target audience and use case
    - Define final outcome and evaluation metrics (success criteria)
- **Data dictionary**
- **Data overview**:
    - source 
    - format 
    - `.head()`, `.info()`, `.describe()`
- **Exploratory Data Analysis (EDA) & Data Cleaning**
  - Explore data distributions and descriptive statistics
  - Handle missing values
  - Handle duplicates
  - Investigate and handle outliers
  - Correct data types and inconsistencies
  - Identify relevant patterns and relationships
  
- **Insights** (bullet-point summary of useful findings)
- **Preprocessing for modeling**
    - Data preprocessing
        - Scaling
        - Enconding
        - Resizing
        - ...
    - Feature engineering:
        - Binning and discretization
        - Feature creation
        - Polynomial features _(NEW)_
        - Power transformations
        - Cyclical transformations (for hours, months,years..) _(NEW)_
        - ...
     - Data Imbalance:
         - SMOTE
         - Class Weights
         - Data Augmentation
    - Feature Selection
        - Correlation matrix for continuous columns
        - Dimentionality Reduction:  _(NEW)_
            - PCA
            - t-SNE
            - UMAP
        - [Scikit-learn](https://scikit-learn.org/stable/modules/feature_selection.html) Feature Selection Techniques: _(NEW)_
            - Variance Threshold (`VarianceThreshold`)
            - Univariate Feature Selection (`SelectKBest`, `SelectPercentile`)
- **Models building** : three models at least ( an ensemble method and a support vector machine are a must)
    - Select and train an initial model/architecture (this will be your baseline model)
    - Optimization for each model:
        - Perform hyperparameter tuning
        - Investigate overfitting and underfitting
        - Apply appropriate techniques to improve generalization
    - Document how you improved each basic version and compare results:
        - Select and justify the final model
- **Model Evaluation & Interpretability:** (Only for the chosen model)
    - Interpret the performance metrics
    - Perform error analysis
    - Interpret model predictions and results
        - `SHAP`
        - `Coefficients`
    - Identify model limitations and potential biases
    - Assess whether the project meets its initial success criteria
- **Conclusion**
  - Model comparison table
  - Best model and justification
  - Discussion (business implications, limitations, future improvements)
- **References & appendix**:
    - tools, 
    - libraries, 
    - sources

---

### 2. Slide Presentation

Your slide deck should follow **Capstone Presentation Guidelines** below. Present only the **best version** of each model and how it improved from the Base model.

**Introduction**
- Introduction on your topic

**Problem framing**
- Problem statement + aim

**Data summary**
- What data are you using and what do the records represent? (bullet points)

**Exploratory Data Analysis (EDA)**
- Key findings: useful insights discovered during analysis

**Modeling approach**
- Brief overview of how you approached modeling (features, preprocessing, model types)

**Model 1** (best version only)
- Best model version (what you did to it Ex: GridSearch, Reguralization)
- Key features & preprocessing
- Performance Metrics and how it compared to the Base Model.
- Include the features that influenced the model

**Model 2** (best version only)
- Best model version (what you did to it Ex: GridSearch, Reguralization)
- Key features & preprocessing
- Performance Metrics and how it compared to the Base Model. 
- Include the features that influenced the model

**Model 3** (best version only)
- Best model version (what you did to it Ex: GridSearch, Reguralization)
- Key features & preprocessing
- Performance Metrics and how it compared to the Base Model. 
- Include the features that influenced the model

**Conclusion / Model comparison**
- Summary table comparing performance across all three models
- Which model is the best? and Why?
- What are the business implications of your findings?
- What are the limitations of your study?
- What are the potential improvements for your study?

**Each student is allocated a maximum of 15 minutes for presentation**

---

## Important Deadlines

- **Capstone submission (notebook + slide deck)**: 27th of December 2026 (Sunday) @ 5:00 pm* — **In Google Classroom**
- **Presentations**: 28th - 30th December 2026 (Monday - Wednesday) @ 6:00 AM to 9:00 PM **[Presentation Schedule TBA on 27th December 2026]**
