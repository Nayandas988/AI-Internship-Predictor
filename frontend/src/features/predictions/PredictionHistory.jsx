import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import { useAuth } from "../../context/useAuth";
import { apiRequest } from "../../lib/api";

const PAGE_SIZE = 10;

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

function formatPercentage(value) {
    const number = Number(value);

    if (!Number.isFinite(number)) {
        return "N/A";
    }

    return `${(number * 100).toFixed(2)}%`;
}

function PredictionHistory() {
    const { token } = useAuth();
    const navigate = useNavigate();

    const [predictions, setPredictions] = useState([]);
    const [totalPredictions, setTotalPredictions] = useState(0);
    const [skip, setSkip] = useState(0);

    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    const [pendingDeleteId, setPendingDeleteId] = useState(null);
    const [deletingId, setDeletingId] = useState(null);
    const [deleteError, setDeleteError] = useState("");
    const [deleteSuccess, setDeleteSuccess] = useState("");

    const [reloadKey, setReloadKey] = useState(0);

    const currentPage = Math.floor(skip / PAGE_SIZE) + 1;

    const totalPages = Math.max(
        1,
        Math.ceil(totalPredictions / PAGE_SIZE)
    );

    useEffect(() => {
        let active = true;

        async function loadHistory() {
            setLoading(true);
            setError("");

            try {
                const response = await apiRequest(
                    `/students/me/predictions?skip=${skip}&limit=${PAGE_SIZE}`,
                    { token }
                );

                if (!active) return;

                setPredictions(response.predictions ?? []);
                setTotalPredictions(response.total_predictions ?? 0);
            } catch (err) {
                if (!active) return;

                setError(
                    err.message || "Unable to load prediction history."
                );
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadHistory();

        return () => {
            active = false;
        };
    }, [token, skip, reloadKey]);

    function handlePageChange(nextPage) {
        if (nextPage < 1 || nextPage > totalPages) return;

        setSkip((nextPage - 1) * PAGE_SIZE);
        setPendingDeleteId(null);
        setDeleteError("");
        setDeleteSuccess("");
    }

    async function handleDeletePrediction(predictionId) {
        if (deletingId !== null) return;

        setDeletingId(predictionId);
        setDeleteError("");
        setDeleteSuccess("");

        try {
            await apiRequest(`/predictions/${predictionId}`, {
                method: "DELETE",
                token,
            });

            setPredictions((previous) =>
                previous.filter(
                    (item) => item.prediction_id !== predictionId
                )
            );

            setTotalPredictions((previous) =>
                Math.max(0, previous - 1)
            );

            setPendingDeleteId(null);
            setDeleteSuccess(
                `Prediction #${predictionId} was deleted successfully.`
            );

            // If the deleted record was the only item on this page,
            // move back to the previous page.
            if (predictions.length === 1 && skip > 0) {
                setSkip(Math.max(0, skip - PAGE_SIZE));
            }
        } catch (err) {
            setDeleteError(
                err.message || "Unable to delete this prediction."
            );
        } finally {
            setDeletingId(null);
        }
    }

    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">
                Loading prediction history...
            </main>
        );
    }

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-10 text-white sm:px-6">
            <div className="mx-auto max-w-5xl">
                <button
                    type="button"
                    onClick={() => navigate("/dashboard")}
                    className="mb-6 inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-blue-500 hover:bg-slate-800 hover:text-white"
                >
                    ← Back to Dashboard
                </button>

                <header className="mb-8">
                    <p className="text-sm font-medium text-blue-400">
                        Your Records
                    </p>

                    <h1 className="mt-2 text-3xl font-bold tracking-tight">
                        Prediction History
                    </h1>
                </header>

                {error && (
                    <div
                        role="alert"
                        className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300"
                    >
                        {error}

                        <button
                            type="button"
                            onClick={() =>
                                setReloadKey((current) => current + 1)
                            }
                            className="ml-2 underline"
                        >
                            Retry
                        </button>
                    </div>
                )}

                {deleteSuccess && (
                    <div
                        role="status"
                        className="mb-6 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-sm text-emerald-300"
                    >
                        {deleteSuccess}
                    </div>
                )}

                {deleteError && (
                    <div
                        role="alert"
                        className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300"
                    >
                        {deleteError}
                    </div>
                )}

                {!error && totalPredictions === 0 && (
                    <section className="rounded-2xl border border-slate-800 bg-slate-900 p-10 text-center">
                        <h2 className="text-xl font-semibold">
                            No predictions yet
                        </h2>

                        <p className="mx-auto mt-3 max-w-md text-sm text-slate-400">
                            Once you generate your first internship
                            prediction, it will appear here.
                        </p>

                        <Link
                            to="/profile"
                            className="mt-6 inline-block rounded-lg bg-blue-600 px-5 py-3 font-semibold text-white transition hover:bg-blue-500"
                        >
                            Complete Your Profile
                        </Link>
                    </section>
                )}

                {predictions.length > 0 && (
                    <>
                        <div className="mb-5 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
                            <p className="text-sm text-slate-400">
                                {totalPredictions} saved prediction
                                {totalPredictions === 1 ? "" : "s"}
                            </p>

                            <p className="text-sm text-slate-400">
                                Showing {skip + 1}–
                                {Math.min(
                                    skip + predictions.length,
                                    totalPredictions
                                )}{" "}
                                of {totalPredictions}
                            </p>
                        </div>

                        <div className="space-y-4">
                            {predictions.map((prediction) => {
                                const successful =
                                    prediction.predicted_class === 1;

                                const isConfirming =
                                    pendingDeleteId === prediction.prediction_id;

                                const isDeleting =
                                    deletingId === prediction.prediction_id;

                                return (
                                    <article
                                        key={prediction.prediction_id}
                                        className="rounded-xl border border-slate-800 bg-slate-900 p-5 transition hover:border-slate-700 sm:p-6"
                                    >
                                        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                                            <div>
                                                <p className="text-xs text-slate-500">
                                                    Prediction #
                                                    {prediction.prediction_id}
                                                </p>

                                                <h2 className="mt-2 text-lg font-semibold">
                                                    {prediction.predicted_label}
                                                </h2>

                                                <p className="mt-1 text-sm text-slate-400">
                                                    {formatDate(prediction.created_at)}
                                                </p>
                                            </div>

                                            <span
                                                className={`w-fit rounded-full px-3 py-1 text-xs font-semibold ${successful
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
                                            <div className="rounded-lg bg-slate-800/80 p-4">
                                                <p className="text-sm text-slate-400">
                                                    Internship success probability
                                                </p>

                                                <p className="mt-2 text-2xl font-bold text-emerald-400">
                                                    {formatPercentage(
                                                        prediction.internship_success_probability
                                                    )}
                                                </p>
                                            </div>

                                            <div className="rounded-lg bg-slate-800/80 p-4">
                                                <p className="text-sm text-slate-400">
                                                    Internship failure probability
                                                </p>

                                                <p className="mt-2 text-2xl font-bold text-red-400">
                                                    {formatPercentage(
                                                        prediction.internship_failure_probability
                                                    )}
                                                </p>
                                            </div>
                                        </div>

                                        <div className="mt-4 flex flex-col gap-3 text-sm text-slate-400 sm:flex-row sm:items-center sm:justify-between">
                                            <span>
                                                Model: {prediction.model_name || "N/A"}
                                            </span>

                                            <div className="flex flex-wrap gap-2">
                                                <button
                                                    type="button"
                                                    onClick={() =>
                                                        navigate(
                                                            `/prediction-history/${prediction.prediction_id}`
                                                        )
                                                    }
                                                    disabled={deletingId !== null}
                                                    className="cursor-pointer rounded-lg border border-blue-500/40 px-4 py-2 font-medium text-blue-400 transition hover:bg-blue-500/10 disabled:cursor-not-allowed disabled:opacity-50"
                                                >
                                                    View Report
                                                </button>

                                                <button
                                                    type="button"
                                                    onClick={() => {
                                                        setPendingDeleteId(
                                                            prediction.prediction_id
                                                        );
                                                        setDeleteError("");
                                                        setDeleteSuccess("");
                                                    }}
                                                    disabled={deletingId !== null}
                                                    className="cursor-pointer rounded-lg border border-red-500/40 px-4 py-2 font-medium text-red-400 transition hover:bg-red-500/10 disabled:cursor-not-allowed disabled:opacity-50"
                                                >
                                                    Delete
                                                </button>
                                            </div>
                                        </div>

                                        {isConfirming && (
                                            <div
                                                className="mt-4 rounded-xl border border-red-500/30 bg-red-500/5 p-4"
                                                role="group"
                                                aria-label={`Confirm deletion of prediction ${prediction.prediction_id}`}
                                            >
                                                <p className="text-sm font-semibold text-white">
                                                    Delete Prediction #
                                                    {prediction.prediction_id}?
                                                </p>

                                                <p className="mt-2 text-sm leading-6 text-slate-400">
                                                    This will permanently
                                                    remove this saved report
                                                    from your prediction history.
                                                    This action cannot be undone.
                                                </p>

                                                <div className="mt-4 flex flex-wrap gap-3">
                                                    <button
                                                        type="button"
                                                        onClick={() =>
                                                            handleDeletePrediction(
                                                                prediction.prediction_id
                                                            )
                                                        }
                                                        disabled={isDeleting}
                                                        className="cursor-pointer rounded-lg bg-red-600 px-4 py-2 text-sm font-semibold text-white transition hover:bg-red-500 disabled:cursor-not-allowed disabled:opacity-50"
                                                    >
                                                        {isDeleting
                                                            ? "Deleting..."
                                                            : "Yes, delete prediction"}
                                                    </button>

                                                    <button
                                                        type="button"
                                                        onClick={() =>
                                                            setPendingDeleteId(null)
                                                        }
                                                        disabled={isDeleting}
                                                        className="cursor-pointer rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 disabled:opacity-50"
                                                    >
                                                        Cancel
                                                    </button>
                                                </div>
                                            </div>
                                        )}
                                    </article>
                                );
                            })}
                        </div>

                        {totalPages > 1 && (
                            <div className="mt-8 flex items-center justify-between border-t border-slate-800 pt-5">
                                <button
                                    type="button"
                                    onClick={() =>
                                        handlePageChange(currentPage - 1)
                                    }
                                    disabled={currentPage === 1}
                                    className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40"
                                >
                                    Previous
                                </button>

                                <span className="text-sm text-slate-400">
                                    Page {currentPage} of {totalPages}
                                </span>

                                <button
                                    type="button"
                                    onClick={() =>
                                        handlePageChange(currentPage + 1)
                                    }
                                    disabled={currentPage >= totalPages}
                                    className="rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-40"
                                >
                                    Next
                                </button>
                            </div>
                        )}
                    </>
                )}

                <p className="mt-8 text-xs leading-6 text-slate-500">
                    These predictions are experimental estimates based on
                    synthetic training data. They are not guarantees of
                    actual internship outcomes.
                </p>
            </div>
        </main>
    );
}

export default PredictionHistory;
