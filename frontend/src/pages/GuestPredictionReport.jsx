
import { Link, useLocation } from "react-router-dom";

import StudentReport from "../features/profile/StudentReport";

function GuestPredictionReport() {
    const location = useLocation();

    const prediction = location.state?.prediction;
    const profile = location.state?.profile;

    // No result is available if the user refreshes the page
    // or opens this URL directly.
    if (!prediction || !profile) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4">
                <div className="w-full max-w-lg rounded-2xl border border-slate-800 bg-slate-900 p-8 text-center">
                    <h1 className="text-2xl font-bold text-white">
                        Guest Report Unavailable
                    </h1>

                    <p className="mt-3 text-sm leading-6 text-slate-400">
                        Your temporary prediction result is unavailable.
                        This can happen if you refreshed the page or opened
                        this link directly.
                    </p>

                    <Link
                        to="/guest-prediction"
                        className="mt-6 inline-flex rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white transition hover:bg-blue-500"
                    >
                        Generate a New Prediction
                    </Link>
                </div>
            </main>
        );
    }

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-8 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-5xl">

                <header className="mb-8">
                    <Link
                        to="/guest-prediction"
                        className="text-sm text-slate-400 transition hover:text-white"
                    >
                        ← Generate Another Prediction
                    </Link>

                    <div className="mt-6">
                        <p className="text-sm font-semibold uppercase tracking-wider text-blue-400">
                            Guest Prediction Report
                        </p>

                        <h1 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                            Your Internship Prediction Results
                        </h1>

                        <p className="mt-3 text-sm leading-6 text-slate-400">
                            Here is the analysis of your submitted profile,
                            including the factors that influenced the model's
                            prediction.
                        </p>
                    </div>
                </header>

                {/* <div className="mb-6 rounded-xl border border-blue-500/20 bg-blue-500/5 p-4">
                    <p className="text-sm leading-6 text-blue-200">
                        <strong>Temporary guest report:</strong> This result
                        has not been saved to a database. It will be lost
                        when this page is refreshed or closed.
                    </p>
                </div> */}


                {/* Prediction Summary */}
                <section className="rounded-2xl border border-slate-800 bg-slate-900 p-6 sm:p-8">
                    <h2 className="text-2xl font-bold text-white">
                        Internship Prediction Report
                    </h2>

                    <p className="mt-2 text-sm text-slate-400">
                        Predicted outcome
                    </p>

                    <h3 className={`mt-3 text-3xl font-bold ${prediction.predicted_class === 1
                        ? "text-emerald-400"
                        : "text-red-400"
                        }`}>
                        {prediction.predicted_label}
                    </h3>

                    <div className="mt-7 grid gap-4 sm:grid-cols-2">
                        <div className="rounded-xl bg-slate-800 p-5">
                            <p className="text-sm text-slate-400">
                                Internship success probability
                            </p>

                            <p className="mt-3 text-3xl font-bold text-emerald-400">
                                {(Number(prediction.internship_success_probability) * 100).toFixed(2)}%
                            </p>
                        </div>

                        <div className="rounded-xl bg-slate-800 p-5">
                            <p className="text-sm text-slate-400">
                                Internship failure probability
                            </p>

                            <p className="mt-3 text-3xl font-bold text-red-400">
                                {(Number(prediction.internship_failure_probability) * 100).toFixed(2)}%
                            </p>
                        </div>
                    </div>

                    <div className="mt-6 grid gap-5 sm:grid-cols-3">
                        <div>
                            <p className="text-sm text-slate-500">
                                Classification threshold
                            </p>
                            <p className="mt-2 font-semibold text-white">
                                {(Number(prediction.classification_threshold) * 100).toFixed(2)}%
                            </p>
                        </div>

                        <div>
                            <p className="text-sm text-slate-500">
                                Model
                            </p>
                            <p className="mt-2 font-semibold text-white">
                                {prediction.model_name}
                            </p>
                        </div>

                        <div>
                            <p className="text-sm text-slate-500">
                                Prediction type
                            </p>
                            <p className="mt-2 font-semibold text-white">
                                Guest prediction
                            </p>
                        </div>
                    </div>
                </section>

                <StudentReport
                    prediction={prediction}
                    profile={profile}
                />

                <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                    <Link
                        to="/guest-prediction"
                        className="rounded-lg bg-blue-600 px-6 py-3 text-center font-semibold text-white transition hover:bg-blue-500"
                    >
                        Try Another Prediction
                    </Link>

                    <Link
                        to="/register"
                        className="rounded-lg border border-slate-700 px-6 py-3 text-center font-semibold text-white transition hover:bg-slate-800"
                    >
                        Create an Account
                    </Link>
                </div>

                <p className="mt-8 text-center text-xs leading-5 text-slate-500">
                    This system uses synthetic training data. Its predictions
                    are experimental estimates, not guarantees of actual
                    internship outcomes.
                </p>
            </div>
        </main>
    );
}

export default GuestPredictionReport;
