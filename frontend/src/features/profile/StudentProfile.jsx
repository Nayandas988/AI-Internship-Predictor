
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useAuth } from "../../context/useAuth";
import { apiRequest, ApiError } from "../../lib/api";

import ProfileForm from "./ProfileForm";
import {
    emptyProfile,
    profileToForm,
    profileSections,
} from "./profileConfig";

// const MIN_LOADING_DURATION = 1500;

// function wait(milliseconds) {
//     return new Promise((resolve) => setTimeout(resolve, milliseconds));
// }

function StudentProfile() {
    const { token } = useAuth();
    const navigate = useNavigate();

    const [initialValues, setInitialValues] = useState(emptyProfile);
    const [loading, setLoading] = useState(true);
    const [saving, setSaving] = useState(false);
    const [predicting, setPredicting] = useState(false);
    const [hasProfile, setHasProfile] = useState(false);

    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    // Load the authenticated user's saved profile
    useEffect(() => {
        let active = true;

        async function loadProfile() {
            setLoading(true);
            setError("");

            try {
                const profile = await apiRequest("/students/me", {
                    token,
                });

                if (active) {
                    setInitialValues(profileToForm(profile));
                    setHasProfile(true);
                }
            } catch (err) {
                if (!active) return;

                if (err instanceof ApiError && err.status === 404) {
                    setInitialValues(emptyProfile);
                    setHasProfile(false);
                } else {
                    setError(
                        err.message ||
                        "Unable to load your student profile."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadProfile();

        return () => {
            active = false;
        };
    }, [token]);

    // Clear previous messages when the user edits the form
    function clearPreviousMessages() {
        setSuccess("");
        setError("");
    }

    // Save or update the student's profile
    async function handleSave(payload) {
        if (saving || predicting) return;

        setSaving(true);
        setError("");
        setSuccess("");

        try {
            const savedProfile = await apiRequest("/students/me", {
                method: "PUT",
                body: payload,
                token,
            });

            setInitialValues(profileToForm(savedProfile));
            setHasProfile(true);

            setSuccess(
                "Your student profile has been saved successfully."
            );
        } catch (err) {
            setError(
                err.message ||
                "Unable to save your student profile."
            );
        } finally {
            setSaving(false);
        }
    }


    async function handlePredict(payload) {
        if (predicting || saving) return;

        setPredicting(true);
        setError("");
        setSuccess("");

        const startTime = Date.now();

        try {
            const result = await apiRequest("/predict", {
                method: "POST",
                token,
                body: {
                    student: payload,
                    include_explanation: true,
                    // include_explanation: false,
                },
            });

            if (!result?.prediction_id) {
                throw new Error(
                    "Prediction was generated, but its ID was not returned."
                );
            }

            // Maintain the same minimum loading duration as guest prediction.
            // const elapsedTime = Date.now() - startTime;
            // const remainingTime = Math.max(
            //     0,
            //     MIN_LOADING_DURATION - elapsedTime
            // );

            // if (remainingTime > 0) {
            //     await wait(remainingTime);
            // }

            // Convert API field names into StudentReport field names.
            const reportProfile = Object.fromEntries(
                profileSections.flatMap((section) =>
                    section.fields.map((field) => [
                        field.key,
                        payload[field.apiKey],
                    ])
                )
            );

            setHasProfile(true);

            // Open the detailed analysis page.
            navigate("/prediction-analysis", {
                state: {
                    prediction: result,
                    profile: reportProfile,
                },
            });

        } catch (err) {
            // const elapsedTime = Date.now() - startTime;
            // const remainingTime = Math.max(
            //     0,
            //     MIN_LOADING_DURATION - elapsedTime
            // );

            // if (remainingTime > 0) {
            //     await wait(remainingTime);
            // }

            setError(
                err.message || "Unable to generate your prediction."
            );
        } finally {
            setPredicting(false);
        }
    }


    // Loading state
    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 text-slate-300">
                Loading your student profile...
            </main>
        );
    }

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-10 text-white sm:px-6">
            <div className="mx-auto max-w-5xl">

                {/* Back to Dashboard */}
                <button
                    type="button"
                    onClick={() => navigate("/dashboard")}
                    className="mb-6 inline-flex cursor-pointer items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-blue-500 hover:bg-slate-800 hover:text-white"
                >
                    ← Back to Dashboard
                </button>

                {/* Page Header */}
                <header className="mb-8">
                    <p className="text-sm font-medium text-blue-400">
                        Student Information
                    </p>

                    <h1 className="mt-2 text-3xl font-bold tracking-tight">
                        {hasProfile
                            ? "Update your profile"
                            : "Complete your profile"}
                    </h1>
                </header>

                {/* Error Message */}
                {error && (
                    <div
                        role="alert"
                        className="mb-6 rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300"
                    >
                        {error}
                    </div>
                )}

                {/* Success Message */}
                {success && (
                    <div
                        role="status"
                        className="mb-6 rounded-lg border border-green-500/30 bg-green-500/10 px-4 py-3 text-sm text-green-300"
                    >
                        {success}
                    </div>
                )}

                {/* Student Profile Form */}
                <ProfileForm
                    key={hasProfile ? "existing-profile" : "new-profile"}
                    initialValues={initialValues}
                    onSubmit={handleSave}
                    onPredict={handlePredict}
                    onValuesChange={clearPreviousMessages}
                    saving={saving}
                    predicting={predicting}
                />
            </div>

            {/* Prediction Loading Overlay */}
            {predicting && (
                <div
                    className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/90 px-4 backdrop-blur-md"
                    role="status"
                    aria-live="polite"
                    aria-label="Generating your internship prediction report"
                >
                    <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-8 text-center shadow-2xl sm:p-10">

                        {/* Animated Brain Icon */}
                        <div className="relative mx-auto flex h-24 w-24 items-center justify-center">
                            <div className="absolute inset-0 animate-ping rounded-full bg-blue-500/10" />

                            <div className="relative flex h-20 w-20 items-center justify-center rounded-full border border-blue-500/30 bg-blue-500/10">
                                <svg
                                    xmlns="http://www.w3.org/2000/svg"
                                    viewBox="0 0 24 24"
                                    fill="none"
                                    stroke="currentColor"
                                    strokeWidth="1.5"
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    className="h-10 w-10 animate-pulse text-blue-400"
                                >
                                    <path d="M12 18V5" />
                                    <path d="M15 13a4.17 4.17 0 0 1-3-4 4.17 4.17 0 0 1-3 4" />
                                    <path d="M17.6 6.5A3 3 0 0 0 12 5a3 3 0 0 0-5.6 1.5A4 4 0 0 0 6 14a4 4 0 0 0 6 4 4 4 0 0 0 6-4 4 4 0 0 0-.4-7.5Z" />
                                </svg>
                            </div>
                        </div>

                        {/* Loading Message */}
                        <h2 className="mt-7 text-2xl font-bold text-white">
                            Generating Your Report
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-400">
                            Please wait while our machine learning model
                            analyses your profile and prepares your
                            personalized explanation.
                        </p>

                        {/* Animated Loading Indicator */}
                        <div className="mt-8 flex items-center justify-center gap-2">
                            {[0, 1, 2].map((item) => (
                                <span
                                    key={item}
                                    className="h-2.5 w-2.5 animate-bounce rounded-full bg-blue-500"
                                    style={{
                                        animationDelay: `${item * 0.15}s`,
                                    }}
                                />
                            ))}
                        </div>

                        <p className="mt-5 text-xs font-medium tracking-wide text-blue-400">
                            ANALYSING YOUR PROFILE...
                        </p>

                        <p className="mt-6 text-xs text-slate-500">
                            This may take a few moments. Please don't close
                            this page.
                        </p>
                    </div>
                </div>
            )}
        </main>
    );
}

export default StudentProfile;
