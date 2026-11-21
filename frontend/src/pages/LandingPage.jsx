
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

function Landing() {

    const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);

    const { isAuthenticated, logout } = useAuth();
    const navigate = useNavigate();

    function handleLogout() {
        logout();
        setShowLogoutConfirm(false);
        navigate("/", { replace: true });
    }

    return (
        <main className="min-h-screen bg-slate-950 text-white">

            {/* Navigation */}
            <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6">
                <Link to="/" className="text-xl font-bold tracking-tight">
                    Intern<span className="text-blue-500">Predict</span>
                </Link>

                <div className="flex items-center gap-4">
                    {isAuthenticated ? (
                        <>
                            <Link
                                to="/dashboard"
                                className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-500"
                            >
                                Dashboard
                            </Link>

                            <button
                                onClick={() => setShowLogoutConfirm(true)}
                                className="text-sm font-medium text-slate-300 transition hover:text-white cursor-pointer"
                            >
                                Logout
                            </button>
                        </>
                    ) : (
                        <>
                            <Link
                                to="/login"
                                className="text-sm font-medium text-slate-300 transition hover:text-white curosr-pointer"
                            >
                                Login
                            </Link>

                            <Link
                                to="/register"
                                className="rounded-lg bg-blue-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-blue-500 cursor-pointer"
                            >
                                Sign Up
                            </Link>
                        </>
                    )}
                </div>
            </nav>

            {/* Hero Section */}
            <section className="mx-auto grid max-w-7xl items-center gap-12 px-6 py-16 lg:grid-cols-2 lg:py-28">

                <div>
                    <div className="inline-flex items-center rounded-full border border-blue-500/20 bg-blue-500/10 px-4 py-2 text-xs font-medium text-blue-400">
                        AI-Based Internship Success Predictor
                    </div>

                    <h1 className="mt-7 text-4xl font-bold leading-tight tracking-tight sm:text-5xl lg:text-6xl">
                        Understand Your
                        <span className="block text-blue-500">
                            Internship Potential
                        </span>
                    </h1>

                    <p className="mt-6 max-w-xl text-base leading-8 text-slate-400">
                        Analyse your academic performance, technical skills,
                        practical experience and communication abilities.
                        Discover what influences your internship success
                        prediction and identify areas for improvement.
                    </p>

                    {/* Main Actions */}
                    <div className="mt-9 flex flex-col gap-4 sm:flex-row">

                        <Link
                            to="/login"
                            className="rounded-xl bg-blue-600 px-7 py-4 text-center font-semibold text-white shadow-lg shadow-blue-600/20 transition hover:-translate-y-0.5 hover:bg-blue-500"
                        >
                            Get Started →
                        </Link>

                        <Link
                            to="/guest-prediction"
                            className="rounded-xl border border-slate-700 bg-slate-900 px-7 py-4 text-center font-semibold text-white transition hover:-translate-y-0.5 hover:border-blue-500 hover:bg-slate-800"
                        >
                            Check Prediction Without Login
                        </Link>
                    </div>

                    <p className="mt-5 text-sm text-slate-500">
                        Guest prediction requires no account or registration.
                    </p>
                </div>

                {/* Feature Preview */}
                <div className="relative">
                    <div className="absolute -inset-5 rounded-3xl bg-blue-600/10 blur-3xl" />

                    <div className="relative space-y-5 rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl sm:p-8">

                        <div>
                            <p className="text-sm font-medium text-slate-400">
                                ANALYSIS OVERVIEW
                            </p>
                            <h2 className="mt-2 text-2xl font-bold">
                                Your Career Profile
                            </h2>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            {[
                                {
                                    title: "Academic Performance",
                                    description: "CGPA and academic background",
                                },
                                {
                                    title: "Technical Skills",
                                    description: "CS fundamentals and projects",
                                },
                                {
                                    title: "Practical Experience",
                                    description: "Internships and competitions",
                                },
                                {
                                    title: "Communication",
                                    description: "English and aptitude",
                                },
                            ].map((item) => (
                                <div
                                    key={item.title}
                                    className="rounded-xl border border-slate-800 bg-slate-950 p-4"
                                >
                                    <h3 className="text-sm font-semibold text-white">
                                        {item.title}
                                    </h3>
                                    <p className="mt-2 text-xs leading-5 text-slate-500">
                                        {item.description}
                                    </p>
                                </div>
                            ))}
                        </div>

                        <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-5">
                            <p className="text-sm font-semibold text-blue-400">
                                Explainable AI Analysis
                            </p>
                            <p className="mt-2 text-sm leading-6 text-slate-400">
                                Understand which profile factors influenced
                                your model prediction and explore suggested
                                development activities.
                            </p>
                        </div>

                        <p className="text-xs leading-5 text-slate-500">
                            Illustrative interface preview. No actual prediction
                            is displayed here.
                        </p>
                    </div>
                </div>
            </section>

            {/* How It Works */}
            <section className="border-t border-slate-800 bg-slate-900/40 px-6 py-20">
                <div className="mx-auto max-w-7xl">

                    <div className="text-center">
                        <p className="text-sm font-semibold uppercase tracking-wider text-blue-400">
                            How It Works
                        </p>

                        <h2 className="mt-3 text-3xl font-bold">
                            Three Simple Steps
                        </h2>

                        <p className="mt-4 text-slate-400">
                            From your profile to an explainable prediction.
                        </p>
                    </div>

                    <div className="mt-12 grid gap-6 md:grid-cols-3">
                        {[
                            {
                                number: "01",
                                title: "Enter Your Profile",
                                description:
                                    "Provide your academic, technical, practical experience and communication details.",
                            },
                            {
                                number: "02",
                                title: "Generate Prediction",
                                description:
                                    "Our trained machine learning model analyses your submitted information.",
                            },
                            {
                                number: "03",
                                title: "Understand Your Results",
                                description:
                                    "Explore prediction factors and suggested development activities.",
                            },
                        ].map((item) => (
                            <div
                                key={item.number}
                                className="rounded-2xl border border-slate-800 bg-slate-900 p-7"
                            >
                                <p className="text-3xl font-bold text-blue-500">
                                    {item.number}
                                </p>

                                <h3 className="mt-5 text-xl font-semibold">
                                    {item.title}
                                </h3>

                                <p className="mt-3 text-sm leading-7 text-slate-400">
                                    {item.description}
                                </p>
                            </div>
                        ))}
                    </div>
                </div>
            </section>

            {/* Important Disclaimer */}
            <section className="mx-auto max-w-7xl px-6 py-12">
                <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-5">
                    <h3 className="font-semibold text-amber-400">
                        Important Disclaimer
                    </h3>

                    <p className="mt-2 text-sm leading-6 text-slate-400">
                        This project currently uses synthetic training data.
                        Predictions are experimental estimates and do not
                        guarantee actual internship outcomes. Model
                        performance must be validated using real-world data
                        before practical deployment.
                    </p>
                </div>
            </section>

            {/* Footer */}
            <footer className="border-t border-slate-800 px-6 py-7">
                <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 text-sm text-slate-500 sm:flex-row">
                    <p>
                        © {new Date().getFullYear()} InternPredict
                    </p>

                    <p>
                        AI-Based Internship Success Prediction and Readiness Analysis System
                    </p>
                </div>
            </footer>


            {/* Logout Confirmation Modal */}
            {showLogoutConfirm && (
                <div
                    className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 px-4 backdrop-blur-sm"
                    onClick={() => setShowLogoutConfirm(false)}
                >
                    <div
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="logout-title"
                        className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl"
                        onClick={(event) => event.stopPropagation()}
                    >
                        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-red-500/10 text-red-400">
                            <svg
                                xmlns="http://www.w3.org/2000/svg"
                                className="h-6 w-6"
                                fill="none"
                                viewBox="0 0 24 24"
                                stroke="currentColor"
                                strokeWidth="2"
                            >
                                <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    d="M17 16l4-4m0 0l-4-4m4 4H9m4 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"
                                />
                            </svg>
                        </div>

                        <h2
                            id="logout-title"
                            className="mt-5 text-xl font-bold text-white"
                        >
                            Confirm Logout
                        </h2>

                        <p className="mt-2 text-sm leading-6 text-slate-400">
                            Are you sure you want to log out of your account?
                            You will need to log in again to access your dashboard
                            and saved prediction history.
                        </p>

                        <div className="mt-7 flex justify-end gap-3">
                            <button
                                type="button"
                                onClick={() => setShowLogoutConfirm(false)}
                                className="rounded-lg border border-slate-700 px-5 py-2.5 text-sm font-semibold text-slate-300 transition hover:bg-slate-800 cursor-pointer"
                            >
                                Cancel
                            </button>

                            <button
                                type="button"
                                onClick={handleLogout}
                                className="rounded-lg bg-red-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-red-500 cursor-pointer"
                            >
                                Yes, Logout
                            </button>
                        </div>
                    </div>
                </div>
            )}

        </main>
    );
}

export default Landing;
