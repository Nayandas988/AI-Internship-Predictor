
import json
import statistics
import time
from pathlib import Path

import pandas as pd

from ml.preprocessing import EXPECTED_FEATURES
from ml.prediction_service import predict_student


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_PATH = (
    PROJECT_ROOT
    / "ml/data/raw/internship_success_dataset_v9_corrected.csv"
)

NORMAL_RUNS = 10
SHAP_RUNS = 5


def benchmark_prediction(student_data, include_explanation, runs):
    # Warm-up: exclude initial model/service initialization.
    predict_student(
        student_data=student_data,
        include_explanation=include_explanation,
    )

    timings = []

    for _ in range(runs):
        start = time.perf_counter()

        predict_student(
            student_data=student_data,
            include_explanation=include_explanation,
        )

        elapsed = time.perf_counter() - start
        timings.append(elapsed * 1000)

    return {
        "runs": runs,
        "mean_ms": statistics.mean(timings),
        "median_ms": statistics.median(timings),
        "min_ms": min(timings),
        "max_ms": max(timings),
    }


def main():
    df = pd.read_csv(DATA_PATH, keep_default_na=False)

    student_data = json.loads(
        df.loc[0, EXPECTED_FEATURES].to_json()
    )

    print("\nML PREDICTION PERFORMANCE BENCHMARK")
    print("=" * 48)

    print("\n1. Normal prediction")
    normal = benchmark_prediction(
        student_data,
        include_explanation=False,
        runs=NORMAL_RUNS,
    )

    print("\n2. Prediction with SHAP")
    shap = benchmark_prediction(
        student_data,
        include_explanation=True,
        runs=SHAP_RUNS,
    )

    for name, result in [
        ("Normal prediction", normal),
        ("SHAP prediction", shap),
    ]:
        print(f"\n{name}")
        for metric, value in result.items():
            print(f"{metric}: {value:.2f}" if isinstance(value, float)
                  else f"{metric}: {value}")

    print("\nSHAP additional average latency:")
    print(
        f"{shap['mean_ms'] - normal['mean_ms']:.2f} ms"
    )


if __name__ == "__main__":
    main()
