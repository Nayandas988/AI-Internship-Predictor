
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

import { useAuth } from "../context/useAuth";
import { apiRequest } from "../lib/api";

function formatPercentage(value) {
    const number = Number(value);

    if (!Number.isFinite(number) || number < 0 || number > 1) {
        return "—";
    }

    return `${(number * 100).toFixed(2)}%`;
}

function formatDate(value) {
    if (!value) return "Date unavailable";

    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return "Date unavailable";
    }

    return date.toLocaleString("en-IN", {
        day: "numeric",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
    });
}

function StatCard({ label, value, description }) {
    return (
        <section className="rounded-xl border border-slate-800 bg-slate-900 p-5">
            <p className="text-sm text-slate-400">{label}</p>

            <p className="mt-3 text-2xl font-bold text-white">
                {value}
            </p>

            {description && (
                <p className="mt-2 text-sm text-slate-500">
                    {description}
                </p>
            )}
        </section>
    );
}

function ProbabilityCard({ label, value, success }) {
    return (
        <div className="rounded-lg bg-slate-800 p-4">
            <p className="text-sm text-slate-400">{label}</p>

            <p
                className={`mt-2 text-2xl font-bold ${success ? "text-emerald-400" : "text-red-400"
                    }`}
            >
                {formatPercentage(value)}
            </p>
        </div>
    );
}

function PredictionCard({ prediction }) {
    const successful = prediction.predicted_class === 1;

    return (
        <article className="rounded-xl border border-slate-800 bg-slate-900 p-5 transition hover:border-slate-600">
            <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                    <p className="text-sm text-slate-500">
                        Prediction #{prediction.prediction_id}
                    </p>

                    <h3 className="mt-2 text-lg font-semibold text-white">
                        {prediction.predicted_label}
                    </h3>

                    <p className="mt-1 text-sm text-slate-400">
                        {formatDate(prediction.created_at)}
                    </p>
                </div>

                <span
                    className={`rounded-full px-3 py-1 text-sm font-semibold ${successful
                        ? "bg-emerald-500/10 text-emerald-400"
                        : "bg-amber-500/10 text-amber-400"
                        }`}
                >
                    {successful
                        ? "Predicted success"
                        : "Predicted not secured"}
                </span>
            </div>

            <div className="mt-5 grid gap-3 sm:grid-cols-2">
                <ProbabilityCard
                    label="Success estimate"
                    value={prediction.internship_success_probability}
                    success
                />

                <ProbabilityCard
                    label="Failure estimate"
                    value={prediction.internship_failure_probability}
                />
            </div>

            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm text-slate-500">
                    Model: {prediction.model_name}
                </p>

                <Link
                    to={`/prediction-history/${prediction.prediction_id}`}
                    className="text-sm font-semibold text-blue-400 hover:text-blue-300"
                >
                    View saved report →
                </Link>
            </div>
        </article>
    );
}

function Dashboard() {
    const { token } = useAuth();

    const [profile, setProfile] = useState(null);
    const [predictions, setPredictions] = useState([]);
    const [totalPredictions, setTotalPredictions] = useState(0);

    const [loading, setLoading] = useState(true);
    const [profileError, setProfileError] = useState("");
    const [historyError, setHistoryError] = useState("");

    const [reloadKey, setReloadKey] = useState(0);

    useEffect(() => {
        let active = true;

        async function fetchDashboard() {
            setLoading(true);
            setProfileError("");
            setHistoryError("");

            const [profileResult, historyResult] =
                await Promise.allSettled([
                    apiRequest("/students/me", { token }),
                    apiRequest(
                        "/students/me/predictions?skip=0&limit=5",
                        { token }
                    ),
                ]);

            if (!active) return;

            if (profileResult.status === "fulfilled") {
                setProfile(profileResult.value);
            } else if (profileResult.reason?.status === 404) {
                setProfile(null);
            } else {
                setProfileError(
                    profileResult.reason?.message ||
                    "Unable to load your student profile."
                );
            }

            if (historyResult.status === "fulfilled") {
                setPredictions(historyResult.value.predictions ?? []);
                setTotalPredictions(
                    historyResult.value.total_predictions ?? 0
                );
            } else {
                setPredictions([]);
                setTotalPredictions(0);
                setHistoryError(
                    historyResult.reason?.message ||
                    "Unable to load prediction history."
                );
            }

            setLoading(false);
        }

        fetchDashboard();

        return () => {
            active = false;
        };
    }, [token, reloadKey]);

    const latestPrediction = predictions[0] ?? null;
    const previousPredictions = predictions.slice(1);

    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">
                <p className="text-base">Loading your dashboard...</p>
            </main>
        );
    }

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-10 text-white sm:px-6">
            <div className="mx-auto max-w-6xl">

                {/* Dashboard header */}
                <header className="mb-8">
                    <p className="text-sm font-semibold text-blue-400">
                        STUDENT OVERVIEW
                    </p>

                    <h1 className="mt-2 text-3xl font-bold tracking-tight sm:text-4xl">
                        Internship Predictor Dashboard
                    </h1>

                    {/* <p className="mt-3 max-w-2xl text-base leading-7 text-slate-400">
                        Manage your student profile, review your prediction
                        activity and track your internship preparation.
                    </p> */}
                </header>

                {/* Error messages */}
                {(profileError || historyError) && (
                    <section
                        role="alert"
                        className="mb-6 rounded-xl border border-red-500/30 bg-red-500/10 p-5"
                    >
                        {profileError && (
                            <p className="text-sm text-red-300">
                                Profile: {profileError}
                            </p>
                        )}

                        {historyError && (
                            <p className="mt-2 text-sm text-red-300">
                                Prediction history: {historyError}
                            </p>
                        )}

                        <button
                            type="button"
                            onClick={() =>
                                setReloadKey((current) => current + 1)
                            }
                            className="mt-4 rounded-lg border border-red-400/40 px-4 py-2 text-sm font-semibold text-red-300 hover:bg-red-500/10"
                        >
                            Try again
                        </button>
                    </section>
                )}

                {/* Dashboard statistics */}
                <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                    <StatCard
                        label="Total predictions"
                        value={historyError ? "—" : totalPredictions}
                        description="Saved prediction records"
                    />

                    <StatCard
                        label="Profile status"
                        value={
                            profileError
                                ? "Unavailable"
                                : profile
                                    ? "Completed"
                                    : "Incomplete"
                        }
                        description={
                            profile
                                ? "Your student profile is saved"
                                : "Complete your profile to get started"
                        }
                    />

                    <StatCard
                        label="Latest success estimate"
                        value={
                            latestPrediction
                                ? formatPercentage(
                                    latestPrediction.internship_success_probability
                                )
                                : "—"
                        }
                        description="From your latest saved prediction"
                    />

                    <StatCard
                        label="Latest prediction"
                        value={
                            latestPrediction
                                ? `#${latestPrediction.prediction_id}`
                                : "Not available"
                        }
                        description={
                            latestPrediction
                                ? formatDate(latestPrediction.created_at)
                                : "Generate your first prediction"
                        }
                    />
                </section>

                {/* Quick actions */}
                <section className="mt-8 rounded-xl border border-slate-800 bg-slate-900 p-6">
                    <h2 className="text-xl font-semibold">
                        Quick actions
                    </h2>

                    <p className="mt-2 text-sm leading-6 text-slate-400">
                        Continue working on your internship preparation.
                    </p>

                    <div className="mt-5 flex flex-wrap gap-3">
                        <Link
                            to="/profile"
                            className="rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-blue-500"
                        >
                            {profile
                                ? "Update Student Profile"
                                : "Complete Student Profile"}
                        </Link>

                        <Link
                            to="/profile"
                            className="rounded-lg border border-slate-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
                        >
                            Generate Prediction
                        </Link>

                        <Link
                            to="/prediction-history"
                            className="rounded-lg border border-slate-700 px-5 py-3 text-sm font-semibold text-white transition hover:bg-slate-800"
                        >
                            View Prediction History
                        </Link>
                    </div>
                </section>

                {/* Latest prediction */}
                {latestPrediction && (
                    <section className="mt-8 rounded-xl border border-blue-500/30 bg-slate-900 p-6">
                        <div className="flex flex-wrap items-center justify-between gap-3">
                            <div>
                                <p className="text-sm font-semibold text-blue-400">
                                    LATEST PREDICTION
                                </p>

                                <h2 className="mt-2 text-2xl font-bold">
                                    Prediction #{latestPrediction.prediction_id}
                                </h2>

                                <p className="mt-2 text-sm text-slate-400">
                                    {formatDate(latestPrediction.created_at)}
                                </p>
                            </div>

                            <span
                                className={`rounded-full px-3 py-2 text-sm font-semibold ${latestPrediction.predicted_class === 1
                                    ? "bg-emerald-500/10 text-emerald-400"
                                    : "bg-amber-500/10 text-amber-400"
                                    }`}
                            >
                                {latestPrediction.predicted_class === 1
                                    ? "Predicted success"
                                    : "Predicted not secured"}
                            </span>
                        </div>

                        <h3 className="mt-6 text-xl font-semibold">
                            {latestPrediction.predicted_label}
                        </h3>

                        <div className="mt-5 grid gap-4 sm:grid-cols-2">
                            <ProbabilityCard
                                label="Internship success estimate"
                                value={
                                    latestPrediction.internship_success_probability
                                }
                                success
                            />

                            <ProbabilityCard
                                label="Internship failure estimate"
                                value={
                                    latestPrediction.internship_failure_probability
                                }
                            />
                        </div>

                        <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
                            <p className="text-sm text-slate-400">
                                Model: {latestPrediction.model_name}
                            </p>

                            <Link
                                to={`/prediction-history/${latestPrediction.prediction_id}`}
                                className="rounded-lg border border-blue-500/40 px-5 py-3 text-sm font-semibold text-blue-400 transition hover:bg-blue-500/10"
                            >
                                Open Saved Report
                            </Link>
                        </div>
                    </section>
                )}

                {/* Previous predictions */}
                <section className="mt-10">
                    <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
                        <div>
                            <h2 className="text-2xl font-semibold">
                                Previous predictions
                            </h2>

                            <p className="mt-2 text-sm text-slate-400">
                                Your earlier saved prediction records.
                            </p>
                        </div>

                        <Link
                            to="/prediction-history"
                            className="text-sm font-semibold text-blue-400 hover:text-blue-300"
                        >
                            View all history →
                        </Link>
                    </div>

                    {historyError ? (
                        <div className="rounded-xl border border-slate-800 bg-slate-900 p-6 text-sm text-slate-400">
                            Prediction history is temporarily unavailable.
                        </div>
                    ) : previousPredictions.length === 0 ? (
                        <div className="rounded-xl border border-slate-800 bg-slate-900 p-8 text-center">
                            <h3 className="text-lg font-semibold">
                                {latestPrediction
                                    ? "No earlier predictions"
                                    : "No predictions yet"}
                            </h3>

                            <p className="mt-2 text-sm leading-6 text-slate-400">
                                {latestPrediction
                                    ? "Your latest prediction is displayed above. Older records will appear here."
                                    : "Generate your first prediction to see your results here."}
                            </p>

                            {!latestPrediction && (
                                <Link
                                    to="/profile"
                                    className="mt-5 inline-block rounded-lg bg-blue-600 px-5 py-3 text-sm font-semibold text-white hover:bg-blue-500"
                                >
                                    Generate Prediction
                                </Link>
                            )}
                        </div>
                    ) : (
                        <div className="space-y-4">
                            {previousPredictions.map((prediction) => (
                                <PredictionCard
                                    key={prediction.prediction_id}
                                    prediction={prediction}
                                />
                            ))}
                        </div>
                    )}
                </section>

                {/* Important limitation */}
                <section className="mt-10 rounded-xl border border-amber-500/30 bg-amber-500/5 p-5">
                    <h3 className="text-sm font-semibold text-amber-300">
                        Important information
                    </h3>

                    <p className="mt-2 text-sm leading-7 text-amber-200/80">
                        Predictions are experimental estimates based on a
                        synthetic dataset. They are not guarantees of actual
                        internship outcomes or measures of your personal ability.
                    </p>
                </section>

            </div>
        </main>
    );
}

export default Dashboard;
