
import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/useAuth";
import { ApiError } from "../../lib/api";

function Register() {
    const { register, isAuthenticated, loading } = useAuth();
    const navigate = useNavigate();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [submitting, setSubmitting] = useState(false);

    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 text-white">
                Checking your session...
            </main>
        );
    }

    if (isAuthenticated) {
        return <Navigate to="/dashboard" replace />;
    }

    async function handleSubmit(event) {
        event.preventDefault();
        setError("");
        setSuccess("");

        const normalizedEmail = email.trim();

        if (password.length < 8 || password.length > 128) {
            setError("Password must contain between 8 and 128 characters.");
            return;
        }

        if (password !== confirmPassword) {
            setError("Passwords do not match.");
            return;
        }

        setSubmitting(true);

        try {
            await register(normalizedEmail, password);

            setSuccess("Account created successfully. Please sign in.");

            navigate("/login", {
                replace: true,
                state: { registeredEmail: normalizedEmail },
            });
        } catch (err) {
            if (err instanceof ApiError) {
                if (err.status === 409) {
                    setError("An account with this email already exists.");
                } else if (err.status === 422) {
                    setError("Please check your email and password details.");
                } else if (err.status === 429) {
                    setError("Too many registration attempts. Please try again later.");
                } else if (err.status === 503) {
                    setError("Registration service is temporarily unavailable.");
                } else {
                    setError(err.message || "Registration failed. Please try again.");
                }
            } else {
                setError(err.message || "Something went wrong.");
            }
        } finally {
            setSubmitting(false);
        }
    }

    return (
        <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-10 text-white">
            <section className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900 p-8 shadow-xl">
                <div className="mb-8 text-center">
                    <p className="mb-3 text-sm font-medium text-blue-400">
                        AI Internship Predictor
                    </p>

                    <h1 className="text-3xl font-bold tracking-tight">
                        Create your account
                    </h1>

                    <p className="mt-2 text-sm text-slate-400">
                        Register to analyze your internship readiness.
                    </p>
                </div>

                <form onSubmit={handleSubmit} className="space-y-5">
                    <div>
                        <label
                            htmlFor="register-email"
                            className="mb-2 block text-sm font-medium text-slate-300"
                        >
                            Email address
                        </label>

                        <input
                            id="register-email"
                            type="email"
                            autoComplete="email"
                            required
                            value={email}
                            onChange={(event) => setEmail(event.target.value)}
                            placeholder="you@example.com"
                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20"
                        />
                    </div>

                    <div>
                        <label
                            htmlFor="register-password"
                            className="mb-2 block text-sm font-medium text-slate-300"
                        >
                            Password
                        </label>

                        <input
                            id="register-password"
                            type="password"
                            autoComplete="new-password"
                            required
                            minLength={8}
                            maxLength={128}
                            value={password}
                            onChange={(event) => setPassword(event.target.value)}
                            placeholder="Minimum 8 characters"
                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20"
                        />
                    </div>

                    <div>
                        <label
                            htmlFor="confirm-password"
                            className="mb-2 block text-sm font-medium text-slate-300"
                        >
                            Confirm password
                        </label>

                        <input
                            id="confirm-password"
                            type="password"
                            autoComplete="new-password"
                            required
                            minLength={8}
                            maxLength={128}
                            value={confirmPassword}
                            onChange={(event) => setConfirmPassword(event.target.value)}
                            placeholder="Re-enter your password"
                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20"
                        />
                    </div>

                    {error && (
                        <div
                            role="alert"
                            className="rounded-lg border border-red-500/30 bg-red-500/10 px-4 py-3 text-sm text-red-300"
                        >
                            {error}
                        </div>
                    )}

                    {success && (
                        <div
                            role="status"
                            className="rounded-lg border border-green-500/30 bg-green-500/10 px-4 py-3 text-sm text-green-300"
                        >
                            {success}
                        </div>
                    )}

                    <button
                        type="submit"
                        disabled={submitting}
                        className="w-full rounded-lg bg-blue-600 px-4 py-3 font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-60"
                    >
                        {submitting ? "Creating account..." : "Create account"}
                    </button>
                </form>

                <p className="mt-6 text-center text-sm text-slate-400">
                    Already have an account?{" "}
                    <Link
                        to="/login"
                        className="font-medium text-blue-400 hover:text-blue-300"
                    >
                        Sign in
                    </Link>
                </p>
            </section>
        </main>
    );
}

export default Register;
