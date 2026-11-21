# AI-Based Internship Success Prediction and Readiness Analysis System

## 1. Project Overview

The **AI-Based Internship Success Prediction and Readiness Analysis System** is an academic project designed to estimate whether a student is likely to secure an internship based on their academic background, technical skills, practical experience, and career preparation.

The system combines Machine Learning prediction with explainable AI (XAI) to provide:

- An estimated probability of securing an internship.
- A binary prediction: Internship Secured or Internship Not Secured.
- Explanations of the factors influencing the prediction.
- Student readiness analysis and improvement recommendations.

The project also aims to examine the gap between students' existing capabilities and the skills expected by employers.

## 2. Project Scope and Prediction Target

The project uses **one binary classification target**:

| Target | Meaning |
|---|---|
| `Internship_Success = 1` | Internship secured |
| `Internship_Success = 0` | Internship not secured |

The prediction model estimates internship success using student profile information.

The following are outside the current prediction scope:

- Full-time employment or PPO conversion prediction.
- Company-tier classification.
- Prediction of post-internship employment outcomes.

Readiness analysis and recommendations are treated separately from the binary classification model.

## 3. Dataset Description

### Dataset information

| Property | Description |
|---|---|
| Dataset version | Corrected v9 |
| Dataset type | Synthetic |
| Total records | 74,999 |
| Student profile predictors | 22 |
| Binary target variables | 1 |
| Total columns | 23 |
| Internship success prevalence | Approximately 52.60% |
| Missing target values | 0 |
| Duplicate records | 0 |

**Dataset location:**

`ml/data/raw/internship_success_dataset_v9_corrected.csv`

### Student profile information

The 22 student profile predictors cover the following areas:

| Category | Information covered |
|---|---|
| Academic Background | Graduation year, department, CGPA, school percentages, diploma information and active backlogs |
| Technical Skills | Core CS fundamentals, competitive programming, GitHub activity, hackathons, projects and certifications |
| Practical Experience | Prior internship or training experience, project complexity and mock interviews |
| Communication and Aptitude | English communication confidence, quantitative aptitude and position of responsibility |
| Career Preferences | Primary target roles |

The complete dataset schema is available in the CSV file.

### Important feature-selection decision

Although the student profile contains 22 predictors, the production prediction model uses **20 approved predictive features**.

The following two profile fields are excluded from model inputs:

- `Diploma Percentage`
- `Has Diploma`

They remain part of the student profile, API input and stored student information. Their exclusion from the model was based on the feature-ablation and production-check work.

## 4. Dataset Inspection and Audit

The project includes supporting reports documenting dataset inspection, exploratory analysis and target auditing.

| Report | Purpose |
|---|---|
| `day1_inspection_report.txt` | Initial dataset inspection |
| `day2_eda_report.txt` | Exploratory data analysis |
| `day7_audit_report.txt` | Dataset and target audit |
| `target_structure_audit.json` | Target structure audit results |
| `v9_experiment_summary.json` | Dataset experiment summary |

Additional academic-feature validation is implemented in:

`ml/scripts/validate_academic_features.py`

This script checks:

- CGPA and percentage ranges.
- Missing academic values.
- Out-of-range academic values.
- Diploma consistency between `Has Diploma` and `Diploma Percentage`.

The latest validation run reported zero missing academic values, zero out-of-range values and zero diploma consistency violations.

## 5. Machine Learning Methodology

### Model selection

The project evaluated multiple classification approaches, including:

- Logistic Regression
- Random Forest
- HistGradientBoosting
- Dummy Classifier as a baseline

Logistic Regression was selected as the production model following the model evaluation and feature-selection process.

### Preprocessing

The preprocessing pipeline includes:

**Numerical features**
- Median imputation.
- Standard scaling.

**Categorical features**
- Most-frequent imputation.
- One-hot encoding.
- Unknown-category handling using `handle_unknown="ignore"`.

The current 20-feature model produces 63 encoded features after preprocessing.

### Prediction output

The model provides:

- Predicted class.
- Predicted internship success probability.
- Predicted internship failure probability.
- Classification threshold.
- Model information.
- Explainability information when requested.

The probability represents a model estimate, not a guarantee of an actual internship outcome.

## 6. Explainable AI (XAI)

SHAP (SHapley Additive exPlanations) is used to explain individual predictions.

The explanation identifies features that contribute positively or negatively to the model's output.

The system provides:

- Feature-level contributions.
- Positive and negative contributing factors.
- Aggregated contributions at the original feature level.
- SHAP-based student prediction explanations.

SHAP explanations describe how the trained model arrived at a prediction. They do not establish that a feature causes internship success or failure.

## 7. Readiness Analysis and Recommendations

The system also provides student readiness analysis and improvement recommendations.

This component is distinct from the binary prediction model.

Its purpose is to help students identify areas where they may need improvement, such as:

- Academic performance.
- Core computer science fundamentals.
- Technical projects.
- Practical experience.
- Competitive programming and hackathons.
- Communication skills.
- Quantitative aptitude.
- Interview preparation.

Recommendations should be interpreted as guidance for improvement, not as guaranteed methods of securing an internship.

## 8. Technology Stack

| Component | Technology |
|---|---|
| Frontend | React, Vite, Tailwind CSS v4 |
| Backend | Python, FastAPI |
| Machine Learning | Pandas, NumPy, Scikit-learn |
| Explainable AI | SHAP |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Authentication | JWT |
| Password Hashing | Argon2 |
| Rate Limiting | Redis |
| Local Infrastructure | Docker and Docker Compose |

## 9. Project Directory Structure

```text
AI-Internship-Predictor/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── database/
│   │   ├── models/
│   │   ├── schemas/
│   │   └── services/
│   ├── migrations/
│   ├── tests/
│   └── requirements.txt
│
├── frontend/
│   ├── public/
│   └── src/
│       ├── components/
│       ├── context/
│       ├── features/
│       ├── lib/
│       └── pages/
│
├── ml/
│   ├── artifacts/
│   ├── data/
│   │   └── raw/
│   ├── reports/
│   ├── scripts/
│   ├── tests/
│   ├── prediction_service.py
│   └── preprocessing.py
│
├── docs/
│   ├── dataset/
│   └── README.md
│
├── docker-compose.yml
├── alembic.ini
├── .env.example
└── .gitignore
```

## 10. Reproducibility and Testing

The project maintains separate test suites for the backend and Machine Learning components.

Latest local verification:

| Component | Result |
|---|---|
| Backend test suite | 87 passed |
| ML test suite | 39 passed |
| Frontend production build | Successful |

The ML scripts used for model training, evaluation, calibration, feature ablation and explainability are available under:

`ml/scripts/`

Model artifacts are available under:

`ml/artifacts/`

Supporting experiment reports are available under:

`ml/reports/`

The frozen corrected v9 dataset should be used when reproducing the current experiments.

## 11. Limitations

The following limitations are important when interpreting the project's results:

1. **Synthetic dataset:** The current model is trained and evaluated using synthetic student records, not a representative real-world student dataset.
2. **Real-world validity:** Current performance metrics do not establish that the model will achieve similar results for actual students.
3. **Model limitations:** Predictions depend on the selected features, training data, preprocessing and model assumptions.
4. **Interpretability limitations:** SHAP explains model behaviour but does not prove causal relationships.
5. **Recommendation limitations:** Readiness recommendations are guidance and cannot guarantee internship selection.

Therefore, the current system should be treated as an academic prototype rather than a validated real-world internship selection tool.

## 12. Future Work and Validation Roadmap

The project follows four development stages:

| Stage | Objective |
|---|---|
| Stage 1 | Complete the application using the frozen synthetic dataset |
| Stage 2 | Obtain mentor verification |
| Stage 3 | Incorporate mentor feedback and required modifications |
| Stage 4 | Collect real-world student data and validate model performance |

Real-world data collection and validation are essential before making claims about practical predictive effectiveness.

---

## Final Note

The primary objective of this project is not simply to predict whether a student will secure an internship. It is to combine prediction, explainability and readiness analysis into a system that helps students understand their current preparation and identify areas for improvement.

**The current results demonstrate implementation and evaluation on synthetic data. Real-world effectiveness remains to be established through future validation.**