
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";

import ProfileForm from "../features/profile/ProfileForm";
import { profileSections, emptyProfile } from "../features/profile/profileConfig";
import { apiRequest, ApiError } from "../lib/api";

// const MIN_LOADING_DURATION = 1500;
const GUEST_PROFILE_KEY = "guest_prediction_profile";

// function wait(milliseconds) {
//     return new Promise((resolve) => setTimeout(resolve, milliseconds));
// }

function getSavedProfile() {
    try {
        const saved = sessionStorage.getItem(GUEST_PROFILE_KEY);

        if (!saved) return emptyProfile;

        const parsed = JSON.parse(saved);

        return {
            ...emptyProfile,
            ...parsed,
        };
    } catch {
        return emptyProfile;
    }
}

function GuestPrediction() {
    const navigate = useNavigate();

    const [initialValues] = useState(getSavedProfile);
    const [error, setError] = useState("");
    const [isGenerating, setIsGenerating] = useState(false);

    function handleValuesChange(values) {
        try {
            sessionStorage.setItem(
                GUEST_PROFILE_KEY,
                JSON.stringify(values)
            );
        } catch {
            // Storage may be unavailable; prediction can still continue.
        }

        setError("");
    }

    async function handlePrediction(payload) {
        if (isGenerating) return;

        setError("");
        setIsGenerating(true);

        const startTime = Date.now();

        try {
            const result = await apiRequest("/guest/predict", {
                method: "POST",
                body: {
                    student: payload,
                    include_explanation: true,
                    // include_explanation: false,
                },
            });

            // const elapsedTime = Date.now() - startTime;
            // const remainingTime = Math.max(
            //     0,
            //     MIN_LOADING_DURATION - elapsedTime
            // );

            // if (remainingTime > 0) {
            //     await wait(remainingTime);
            // }

            const reportProfile = Object.fromEntries(
                profileSections.flatMap((section) =>
                    section.fields.map((field) => [
                        field.key,
                        payload[field.apiKey],
                    ])
                )
            );

            navigate("/guest-prediction/report", {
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

            if (err instanceof ApiError) {
                if (err.status === 429) {
                    setError(
                        "You have reached the guest prediction limit. Please try again later."
                    );
                } else if (err.status === 503) {
                    setError(
                        "The prediction service is temporarily unavailable. Please try again later."
                    );
                } else {
                    setError(err.message);
                }
            } else {
                setError("Something went wrong. Please try again.");
            }
        } finally {
            setIsGenerating(false);
        }
    }

    function handleStartFresh() {
        sessionStorage.removeItem(GUEST_PROFILE_KEY);
        window.location.reload();
    }

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-8 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-5xl">

                <header className="mb-8">
                    <Link
                        to="/"
                        className="inline-flex items-center text-sm text-slate-400 transition hover:text-white"
                    >
                        ← Back to Home
                    </Link>

                    <div className="mt-6">
                        <p className="text-sm font-semibold uppercase tracking-wider text-blue-400">
                            Guest Prediction
                        </p>

                        <h1 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                            Check Your Internship Success Prediction
                        </h1>

                        <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-400">
                            Enter your academic background, technical skills,
                            practical experience, and communication details.
                            Our machine learning model will analyse your
                            submitted profile.
                        </p>
                    </div>
                </header>

                <div className="mb-6 rounded-xl border border-blue-500/20 bg-blue-500/5 p-4">
                    <p className="text-sm leading-6 text-blue-200">
                        <strong>Guest mode:</strong> No account or login is
                        required. Your prediction is temporary and will not
                        be saved to your student profile or prediction history.
                        Your form entries are temporarily retained in this
                        browser tab so you can edit them and try again.
                    </p>
                </div>

                {error && (
                    <div
                        role="alert"
                        className="mb-6 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm leading-6 text-red-300"
                    >
                        {error}
                    </div>
                )}

                <ProfileForm
                    key="guest-profile-form"
                    initialValues={initialValues}
                    showSaveButton={false}
                    predicting={isGenerating}
                    onPredict={handlePrediction}
                    onValuesChange={handleValuesChange}
                />

                <button
                    type="button"
                    onClick={handleStartFresh}
                    disabled={isGenerating}
                    className="mt-5 text-sm text-slate-500 underline underline-offset-4 transition hover:text-white disabled:opacity-50"
                >
                    Clear saved form and start fresh
                </button>

                <p className="mt-8 text-center text-sm text-slate-500">
                    Want to save your predictions and access them later?{" "}
                    <Link
                        to="/register"
                        className="font-medium text-blue-400 hover:text-blue-300"
                    >
                        Create an account
                    </Link>
                </p>
            </div>

            {isGenerating && (
                <div
                    className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/90 px-4 backdrop-blur-md"
                    role="status"
                    aria-live="polite"
                    aria-label="Generating your internship prediction report"
                >
                    <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-8 text-center shadow-2xl sm:p-10">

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

                        <h2 className="mt-7 text-2xl font-bold text-white">
                            Generating Your Report
                        </h2>

                        <p className="mt-3 text-sm leading-6 text-slate-400">
                            Please wait while our machine learning model
                            analyses your profile and prepares your
                            personalized explanation.
                        </p>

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

export default GuestPrediction;


// import { useState } from "react";
// import { Link, useNavigate } from "react-router-dom";

// import ProfileForm from "../features/profile/ProfileForm";
// import { profileSections } from "../features/profile/profileConfig";
// import { apiRequest, ApiError } from "../lib/api";

// const MIN_LOADING_DURATION = 1500;

// function wait(milliseconds) {
//     return new Promise((resolve) => setTimeout(resolve, milliseconds));
// }

// function GuestPrediction() {
//     const navigate = useNavigate();

//     const [error, setError] = useState("");
//     const [isGenerating, setIsGenerating] = useState(false);

//     async function handlePrediction(payload) {
//         if (isGenerating) return;

//         setError("");
//         setIsGenerating(true);

//         const startTime = Date.now();

//         try {
//             const result = await apiRequest("/guest/predict", {
//                 method: "POST",
//                 body: {
//                     student: payload,
//                     include_explanation: true,
//                 },
//             });

//             // Ensure the loading animation remains visible
//             // for at least 1.5 seconds.
//             const elapsedTime = Date.now() - startTime;
//             const remainingTime = Math.max(
//                 0,
//                 MIN_LOADING_DURATION - elapsedTime
//             );

//             if (remainingTime > 0) {
//                 await wait(remainingTime);
//             }

//             const reportProfile = Object.fromEntries(
//                 profileSections.flatMap((section) =>
//                     section.fields.map((field) => [
//                         field.key,
//                         payload[field.apiKey],
//                     ])
//                 )
//             );

//             navigate("/guest-prediction/report", {
//                 state: {
//                     prediction: result,
//                     profile: reportProfile,
//                 },
//             });
//         } catch (err) {
//             // Maintain the same minimum duration when an error occurs.
//             const elapsedTime = Date.now() - startTime;
//             const remainingTime = Math.max(
//                 0,
//                 MIN_LOADING_DURATION - elapsedTime
//             );

//             if (remainingTime > 0) {
//                 await wait(remainingTime);
//             }

//             if (err instanceof ApiError) {
//                 if (err.status === 429) {
//                     setError(
//                         "You have reached the guest prediction limit. Please try again later."
//                     );
//                 } else if (err.status === 503) {
//                     setError(
//                         "The prediction service is temporarily unavailable. Please try again later."
//                     );
//                 } else {
//                     setError(err.message);
//                 }
//             } else {
//                 setError("Something went wrong. Please try again.");
//             }
//         } finally {
//             setIsGenerating(false);
//         }
//     }

//     return (
//         <main className="min-h-screen bg-slate-950 px-4 py-8 sm:px-6 lg:px-8">
//             <div className="mx-auto max-w-5xl">

//                 <header className="mb-8">
//                     <Link
//                         to="/"
//                         className="inline-flex items-center text-sm text-slate-400 transition hover:text-white"
//                     >
//                         ← Back to Home
//                     </Link>

//                     <div className="mt-6">
//                         <p className="text-sm font-semibold uppercase tracking-wider text-blue-400">
//                             Guest Prediction
//                         </p>

//                         <h1 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
//                             Check Your Internship Success Prediction
//                         </h1>

//                         <p className="mt-3 max-w-3xl text-sm leading-6 text-slate-400">
//                             Enter your academic background, technical skills,
//                             practical experience, and communication details.
//                             Our machine learning model will analyse your
//                             submitted profile.
//                         </p>
//                     </div>
//                 </header>

//                 <div className="mb-6 rounded-xl border border-blue-500/20 bg-blue-500/5 p-4">
//                     <p className="text-sm leading-6 text-blue-200">
//                         <strong>Guest mode:</strong> No account or login is
//                         required. Your prediction is temporary and will not
//                         be saved to your student profile or prediction history.
//                     </p>
//                 </div>

//                 {error && (
//                     <div
//                         role="alert"
//                         className="mb-6 rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm leading-6 text-red-300"
//                     >
//                         {error}
//                     </div>
//                 )}

//                 <ProfileForm
//                     showSaveButton={false}
//                     predicting={isGenerating}
//                     onPredict={handlePrediction}
//                     onValuesChange={() => setError("")}
//                 />

//                 <p className="mt-8 text-center text-sm text-slate-500">
//                     Want to save your predictions and access them later?{" "}
//                     <Link
//                         to="/register"
//                         className="font-medium text-blue-400 hover:text-blue-300"
//                     >
//                         Create an account
//                     </Link>
//                 </p>
//             </div>

//             {/* Prediction Loading Overlay */}
//             {isGenerating && (
//                 <div
//                     className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/90 px-4 backdrop-blur-md"
//                     role="status"
//                     aria-live="polite"
//                     aria-label="Generating your internship prediction report"
//                 >
//                     <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-8 text-center shadow-2xl sm:p-10">

//                         {/* Animated Brain Icon */}
//                         <div className="relative mx-auto flex h-24 w-24 items-center justify-center">
//                             <div className="absolute inset-0 animate-ping rounded-full bg-blue-500/10" />

//                             <div className="relative flex h-20 w-20 items-center justify-center rounded-full border border-blue-500/30 bg-blue-500/10">
//                                 <svg
//                                     xmlns="http://www.w3.org/2000/svg"
//                                     viewBox="0 0 24 24"
//                                     fill="none"
//                                     stroke="currentColor"
//                                     strokeWidth="1.5"
//                                     strokeLinecap="round"
//                                     strokeLinejoin="round"
//                                     className="h-10 w-10 animate-pulse text-blue-400"
//                                 >
//                                     <path d="M12 18V5" />
//                                     <path d="M15 13a4.17 4.17 0 0 1-3-4 4.17 4.17 0 0 1-3 4" />
//                                     <path d="M17.6 6.5A3 3 0 0 0 12 5a3 3 0 0 0-5.6 1.5A4 4 0 0 0 6 14a4 4 0 0 0 6 4 4 4 0 0 0 6-4 4 4 0 0 0-.4-7.5Z" />
//                                 </svg>
//                             </div>
//                         </div>

//                         {/* Loading Message */}
//                         <h2 className="mt-7 text-2xl font-bold text-white">
//                             Generating Your Report
//                         </h2>

//                         <p className="mt-3 text-sm leading-6 text-slate-400">
//                             Please wait while our machine learning model
//                             analyses your profile and prepares your
//                             personalized explanation.
//                         </p>

//                         {/* Animated Loading Indicator */}
//                         <div className="mt-8 flex items-center justify-center gap-2">
//                             {[0, 1, 2].map((item) => (
//                                 <span
//                                     key={item}
//                                     className="h-2.5 w-2.5 animate-bounce rounded-full bg-blue-500"
//                                     style={{
//                                         animationDelay: `${item * 0.15}s`,
//                                     }}
//                                 />
//                             ))}
//                         </div>

//                         <p className="mt-5 text-xs font-medium tracking-wide text-blue-400">
//                             ANALYSING YOUR PROFILE...
//                         </p>

//                         <p className="mt-6 text-xs text-slate-500">
//                             This may take a few moments. Please don't close
//                             this page.
//                         </p>
//                     </div>
//                 </div>
//             )}
//         </main>
//     );
// }

// export default GuestPrediction;
