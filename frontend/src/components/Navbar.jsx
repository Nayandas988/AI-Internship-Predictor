
import { useEffect, useState } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/useAuth";

const navigationLinks = [
    { label: "Dashboard", path: "/dashboard" },
    { label: "Profile", path: "/profile" },
    { label: "Prediction History", path: "/prediction-history" },
];

function Navbar() {
    const { user, logout } = useAuth();
    const navigate = useNavigate();

    const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
    const [logoutModalOpen, setLogoutModalOpen] = useState(false);

    // Close modal using Escape and prevent background scrolling.
    useEffect(() => {
        if (!logoutModalOpen) return;

        function handleKeyDown(event) {
            if (event.key === "Escape") {
                setLogoutModalOpen(false);
            }
        }

        document.addEventListener("keydown", handleKeyDown);
        document.body.style.overflow = "hidden";

        return () => {
            document.removeEventListener("keydown", handleKeyDown);
            document.body.style.overflow = "";
        };
    }, [logoutModalOpen]);

    function handleLogoutRequest() {
        setMobileMenuOpen(false);
        setLogoutModalOpen(true);
    }

    function cancelLogout() {
        setLogoutModalOpen(false);
    }

    function confirmLogout() {
        setLogoutModalOpen(false);
        logout();
        navigate("/login", { replace: true });
    }

    function linkClass(isActive) {
        return `block rounded-lg px-4 py-2.5 text-sm font-medium transition ${isActive
            ? "bg-blue-600/15 text-blue-400"
            : "text-slate-300 hover:bg-slate-800 hover:text-white"
            }`;
    }

    return (
        <>
            <header className="sticky top-0 z-50 border-b border-slate-800 bg-slate-950/95 backdrop-blur">
                <nav
                    className="mx-auto flex max-w-7xl items-center justify-between px-4 py-4 sm:px-6"
                    aria-label="Main navigation"
                >
                    {/* Application logo */}
                    <NavLink
                        // to="/dashboard"
                        to="/"
                        className="flex items-center gap-3"
                        onClick={() => setMobileMenuOpen(false)}
                    >
                        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-lg font-bold text-white">
                            IP
                        </div>

                        <div>
                            <p className="text-sm font-bold text-white sm:text-base">
                                {/* Internship Predictor */}
                                Intern<span className="text-blue-500">Predict</span>
                            </p>
                            <p className="text-xs text-slate-500">
                                Student Portal
                            </p>
                        </div>
                    </NavLink>

                    {/* Desktop navigation */}
                    <div className="hidden items-center gap-2 lg:flex">
                        {navigationLinks.map((link) => (
                            <NavLink
                                key={link.path}
                                to={link.path}
                                end={link.path === "/dashboard"}
                                className={({ isActive }) =>
                                    linkClass(isActive)
                                }
                            >
                                {link.label}
                            </NavLink>
                        ))}
                    </div>

                    {/* Desktop user and logout */}
                    <div className="hidden items-center gap-4 lg:flex">
                        <div className="max-w-48 text-right">
                            <p className="truncate text-sm text-slate-300">
                                {user?.email || "Student"}
                            </p>
                            <p className="text-xs text-slate-500">
                                Signed in
                            </p>
                        </div>

                        <button
                            type="button"
                            onClick={handleLogoutRequest}
                            className="rounded-lg border border-red-500/30 px-4 py-2.5 text-sm font-semibold text-red-400 transition hover:bg-red-500/10 cursor-pointer"
                        >
                            Logout
                        </button>
                    </div>

                    {/* Mobile menu button */}
                    <button
                        type="button"
                        onClick={() =>
                            setMobileMenuOpen((previous) => !previous)
                        }
                        aria-label={
                            mobileMenuOpen
                                ? "Close navigation menu"
                                : "Open navigation menu"
                        }
                        aria-expanded={mobileMenuOpen}
                        className="rounded-lg border border-slate-700 p-2 text-slate-300 hover:bg-slate-800 lg:hidden"
                    >
                        {mobileMenuOpen ? (
                            <svg
                                xmlns="http://www.w3.org/2000/svg"
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="2"
                                className="h-6 w-6"
                            >
                                <path
                                    strokeLinecap="round"
                                    d="M6 6l12 12M18 6L6 18"
                                />
                            </svg>
                        ) : (
                            <svg
                                xmlns="http://www.w3.org/2000/svg"
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="2"
                                className="h-6 w-6"
                            >
                                <path
                                    strokeLinecap="round"
                                    d="M4 6h16M4 12h16M4 18h16"
                                />
                            </svg>
                        )}
                    </button>
                </nav>

                {/* Mobile navigation */}
                {mobileMenuOpen && (
                    <div className="border-t border-slate-800 px-4 py-4 sm:px-6 lg:hidden">
                        <div className="space-y-2">
                            {navigationLinks.map((link) => (
                                <NavLink
                                    key={link.path}
                                    to={link.path}
                                    end={link.path === "/dashboard"}
                                    onClick={() => setMobileMenuOpen(false)}
                                    className={({ isActive }) =>
                                        linkClass(isActive)
                                    }
                                >
                                    {link.label}
                                </NavLink>
                            ))}
                        </div>

                        <div className="mt-4 border-t border-slate-800 pt-4">
                            <p className="mb-3 truncate text-sm text-slate-400">
                                {user?.email || "Student"}
                            </p>

                            <button
                                type="button"
                                onClick={handleLogoutRequest}
                                className="w-full rounded-lg border border-red-500/30 px-4 py-3 text-left text-sm font-semibold text-red-400 hover:bg-red-500/10"
                            >
                                Logout
                            </button>
                        </div>
                    </div>
                )}
            </header>

            {/* Logout confirmation modal */}
            {logoutModalOpen && (
                <div
                    className="fixed inset-0 z-[100] flex items-center justify-center bg-black/70 px-4 backdrop-blur-sm"
                    onClick={cancelLogout}
                >
                    <section
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="logout-title"
                        aria-describedby="logout-description"
                        onClick={(event) => event.stopPropagation()}
                        className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl shadow-black/40"
                    >
                        <div className="mb-5 flex h-12 w-12 items-center justify-center rounded-full bg-red-500/10">
                            <svg
                                xmlns="http://www.w3.org/2000/svg"
                                viewBox="0 0 24 24"
                                fill="none"
                                stroke="currentColor"
                                strokeWidth="1.8"
                                className="h-6 w-6 text-red-400"
                            >
                                <path
                                    strokeLinecap="round"
                                    strokeLinejoin="round"
                                    d="M15.75 9V5.25A2.25 2.25 0 0013.5 3h-6A2.25 2.25 0 005.25 5.25v13.5A2.25 2.25 0 007.5 21h6a2.25 2.25 0 002.25-2.25V15M18 15l3-3m0 0l-3-3m3 3H9"
                                />
                            </svg>
                        </div>

                        <h2
                            id="logout-title"
                            className="text-xl font-bold text-white"
                        >
                            Are you sure you want to log out?
                        </h2>

                        <p
                            id="logout-description"
                            className="mt-3 text-sm leading-6 text-slate-400"
                        >
                            You will need to sign in again to access your
                            dashboard, student profile and saved prediction
                            reports.
                        </p>

                        <div className="mt-7 flex flex-col-reverse gap-3 sm:flex-row sm:justify-end">
                            <button
                                type="button"
                                autoFocus
                                onClick={cancelLogout}
                                className="rounded-lg border border-slate-700 px-5 py-2.5 text-sm font-semibold text-slate-300 transition hover:bg-slate-800 hover:text-white cursor-pointer"
                            >
                                Cancel
                            </button>

                            <button
                                type="button"
                                onClick={confirmLogout}
                                className="rounded-lg bg-red-600 px-5 py-2.5 text-sm font-semibold text-white transition hover:bg-red-500 cursor-pointer"
                            >
                                Yes, Logout
                            </button>
                        </div>
                    </section>
                </div>
            )}
        </>
    );
}

export default Navbar;
