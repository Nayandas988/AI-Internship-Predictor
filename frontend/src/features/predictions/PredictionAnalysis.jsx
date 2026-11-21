
import { Link, useLocation } from "react-router-dom";

import StudentReport from "../profile/StudentReport";

function formatPercentage(value) {
    const number = Number(value);

    return Number.isFinite(number)
        ? `${(number * 100).toFixed(2)}%`
        : "Unavailable";
}

function PredictionAnalysis() {
    const location = useLocation();

    const prediction = location.state?.prediction;
    const profile = location.state?.profile;

    // The analysis needs the exact prediction and submitted profile.
    if (!prediction || !profile) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4">
                <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-slate-900 p-8 text-center">
                    <h1 className="text-2xl font-bold text-white">
                        Prediction Analysis Unavailable
                    </h1>

                    <p className="mt-3 text-sm leading-6 text-slate-400">
                        The analysis data is not available in this page
                        session. You can generate a new prediction or
                        open one of your saved reports.
                    </p>

                    <div className="mt-6 flex flex-col justify-center gap-3 sm:flex-row">
                        <Link
                            to="/profile"
                            className="rounded-lg bg-blue-600 px-5 py-3 font-semibold text-white transition hover:bg-blue-500"
                        >
                            Generate Prediction
                        </Link>

                        <Link
                            to="/prediction-history"
                            className="rounded-lg border border-slate-700 px-5 py-3 font-semibold text-white transition hover:bg-slate-800"
                        >
                            Prediction History
                        </Link>
                    </div>
                </div>
            </main>
        );
    }

    const isSuccessful = prediction.predicted_class === 1;

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-8 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-5xl">

                {/* Page Header */}
                <header className="mb-8">
                    <Link
                        to="/dashboard"
                        className="text-sm text-slate-400 transition hover:text-white"
                    >
                        ← Back to Dashboard
                    </Link>

                    <div className="mt-6">
                        <p className="text-sm font-semibold uppercase tracking-wider text-blue-400">
                            Your Prediction Analysis
                        </p>

                        <h1 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                            Your Internship Prediction Results
                        </h1>

                        <p className="mt-3 text-sm leading-6 text-slate-400">
                            Here is the analysis of your submitted profile,
                            including the factors that influenced the
                            model's prediction.
                        </p>
                    </div>
                </header>

                {/* Saved Prediction Notice */}
                <div className="mb-6 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-4">
                    <p className="text-sm leading-6 text-emerald-200">
                        <strong>Saved prediction:</strong> This prediction
                        has been saved to your account and is available
                        in your Prediction History.
                    </p>
                </div>

                {/* Prediction Summary */}
                <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8">
                    <h2 className="text-2xl font-bold text-white">
                        Internship Prediction Report
                    </h2>

                    <p className="mt-2 text-sm text-slate-400">
                        Predicted outcome
                    </p>

                    <h3
                        className={`mt-3 text-3xl font-bold ${isSuccessful
                                ? "text-emerald-400"
                                : "text-red-400"
                            }`}
                    >
                        {prediction.predicted_label}
                    </h3>

                    <div className="mt-7 grid gap-4 sm:grid-cols-2">
                        <div className="rounded-xl bg-slate-800 p-5">
                            <p className="text-sm text-slate-400">
                                Internship success probability
                            </p>

                            <p className="mt-3 text-3xl font-bold text-emerald-400">
                                {formatPercentage(
                                    prediction.internship_success_probability
                                )}
                            </p>
                        </div>

                        <div className="rounded-xl bg-slate-800 p-5">
                            <p className="text-sm text-slate-400">
                                Internship failure probability
                            </p>

                            <p className="mt-3 text-3xl font-bold text-red-400">
                                {formatPercentage(
                                    prediction.internship_failure_probability
                                )}
                            </p>
                        </div>
                    </div>

                    <div className="mt-6 grid gap-5 sm:grid-cols-3">
                        <div>
                            <p className="text-sm text-slate-500">
                                Classification threshold
                            </p>
                            <p className="mt-2 font-semibold text-white">
                                {formatPercentage(
                                    prediction.classification_threshold
                                )}
                            </p>
                        </div>

                        <div>
                            <p className="text-sm text-slate-500">
                                Model
                            </p>
                            <p className="mt-2 font-semibold text-white">
                                {prediction.model_name || "Unavailable"}
                            </p>
                        </div>

                        <div>
                            <p className="text-sm text-slate-500">
                                Prediction ID
                            </p>
                            <p className="mt-2 font-semibold text-white">
                                #{prediction.prediction_id}
                            </p>
                        </div>
                    </div>
                </section>

                {/* Detailed SHAP Analysis and Recommendations */}
                <StudentReport
                    prediction={prediction}
                    profile={profile}
                />

                {/* Navigation Actions */}
                <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                    <Link
                        to="/profile"
                        className="rounded-lg bg-blue-600 px-6 py-3 text-center font-semibold text-white transition hover:bg-blue-500"
                    >
                        Generate Another Prediction
                    </Link>

                    <Link
                        to="/prediction-history"
                        className="rounded-lg border border-slate-700 px-6 py-3 text-center font-semibold text-white transition hover:bg-slate-800"
                    >
                        View Prediction History
                    </Link>
                </div>

                <p className="mt-8 text-center text-xs leading-5 text-slate-500">
                    This system uses synthetic training data. Its
                    predictions are experimental estimates, not guarantees
                    of actual internship outcomes.
                </p>
            </div>
        </main>
    );
}

export default PredictionAnalysis;
