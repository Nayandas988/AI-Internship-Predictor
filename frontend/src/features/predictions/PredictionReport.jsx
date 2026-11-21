import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import { useAuth } from "../../context/useAuth";
import { apiRequest } from "../../lib/api";

const FEATURE_LABELS = {
    "English Communication & Technical Explanation Confidence":
        "English communication confidence",
    "English Confidence":
        "English communication confidence",
    "Number of Completed Technical Projects on Resume":
        "Completed technical projects",
    "Number of Completed Projects":
        "Completed technical projects",
    "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)":
        "Core computer science fundamentals",
    "Core CS Fundamentals Knowledge":
        "Core computer science fundamentals",
    "GitHub Activity & Version Control Usage":
        "GitHub and version control activity",
    "GitHub Activity":
        "GitHub and version control activity",
    "Highest Complexity Level of Your Best Project":
        "Technical project complexity",
    "Project Complexity":
        "Technical project complexity",
    "Quantitative Aptitude & Logical Reasoning Preparedness":
        "Quantitative aptitude and logical reasoning",
    "Quant Aptitude":
        "Quantitative aptitude and logical reasoning",
    "Prior Mini-Internship / Industrial Training / Research Internship":
        "Prior internship or industrial training",
    "Prior Internship":
        "Prior internship or industrial training",
    "Highest Contest Rating / Competitive Programming Level":
        "Competitive programming experience",
    "Contest Rating":
        "Competitive programming experience",
    "Number of Relevant Technical Certifications Completed":
        "Relevant technical certifications",
    "Certifications":
        "Relevant technical certifications",
    "Active Backlogs":
        "Active backlogs",
    "CGPA":
        "Academic performance (CGPA)",
    "Number of Hackathons or Coding Competitions Participated In":
        "Hackathon participation",
    "Hackathons":
        "Hackathon participation",
    "Hackathon / Technical Competition Wins or Finalist Finishes":
        "Hackathon achievements",
    "Wins":
        "Hackathon achievements",
    "Number of Mock Interviews Taken":
        "Mock interview practice",
    "Mock Interviews":
        "Mock interview practice",
    "Position of Responsibility":
        "Leadership and responsibility",
    "Graduation Year":
        "Graduation year",
    "10th Percentage":
        "Class 10 academic performance",
    "12th Percentage":
        "Class 12 academic performance",
    "Department":
        "Academic department",
    "Primary Target Roles":
        "Preferred career role",
};

const FEATURE_DESCRIPTIONS = {
    "English communication confidence":
        "The model learned an association between communication confidence and internship outcomes. Clear communication can matter in interviews and technical discussions, but this result is not a guarantee.",
    "Completed technical projects":
        "The model considers project work as evidence of practical implementation experience. The quality and relevance of a project still matter beyond the project count.",
    "Core computer science fundamentals":
        "This represents the model's learned association with foundational knowledge such as DBMS, operating systems, computer networks and OOP concepts.",
    "GitHub and version control activity":
        "The model uses GitHub activity as a signal related to coding practice and project collaboration. Activity alone does not establish code quality.",
    "Technical project complexity":
        "The model associates project complexity with the depth of practical problem-solving demonstrated in a student's work.",
    "Quantitative aptitude and logical reasoning":
        "This reflects the model's learned association with aptitude and reasoning preparedness, which may be relevant to screening assessments.",
    "Prior internship or industrial training":
        "The model considers previous internship or industry exposure as a possible indicator of familiarity with professional work.",
    "Competitive programming experience":
        "The model uses contest experience as one signal related to problem-solving practice. Contest ratings do not measure every software engineering skill.",
    "Relevant technical certifications":
        "The model considers certifications as one indicator of structured learning. A certificate by itself does not prove practical proficiency.",
    "Active backlogs":
        "The model learned an association between active backlogs and internship outcomes. Employer eligibility rules vary, so this should not be treated as a universal rule.",
    "Academic performance (CGPA)":
        "The model considers CGPA as one academic signal. It is only one part of a student's overall profile.",
    "Hackathon participation":
        "The model uses hackathon participation as a signal related to collaborative building and time-bound problem-solving experience.",
    "Hackathon achievements":
        "The model considers competition achievements as one signal of demonstrated performance in those events.",
    "Mock interview practice":
        "The model uses mock interview practice as a signal related to interview preparation.",
    "Leadership and responsibility":
        "The model considers positions of responsibility as one signal related to initiative and teamwork.",
    "Graduation year":
        "Graduation year is part of the profile information used by the model. Its influence reflects patterns in the synthetic training data.",
    "Class 10 academic performance":
        "This academic result is included in the profile. Its model association should not be interpreted as a direct measure of internship ability.",
    "Class 12 academic performance":
        "This academic result is included in the profile. Its model association should not be interpreted as a direct measure of internship ability.",
    "Academic department":
        "The model may learn different patterns across academic departments in the synthetic dataset.",
    "Preferred career role":
        "The selected target role is used as profile context. Different roles may have different patterns in the synthetic training data.",
};


const PROFILE_GROUPS = [
    {
        title: "Academic Background",
        fields: [
            ["graduation_year", "Graduation year"],
            ["department", "Department"],
            ["primary_target_roles", "Primary target role"],
            ["cgpa", "CGPA"],
            ["tenth_percentage", "Class 10 percentage"],
            ["twelfth_percentage", "Class 12 percentage"],
            ["diploma_percentage", "Diploma percentage"],
            ["has_diploma", "Has diploma"],
        ],
    },
    {
        title: "Technical Skills",
        fields: [
            ["core_cs_fundamentals", "Core CS fundamentals"],
            ["contest_rating", "Contest rating"],
            ["github_activity", "GitHub activity"],
            ["completed_projects", "Completed projects"],
            ["project_complexity", "Project complexity"],
            ["certifications", "Certifications"],
        ],
    },
    {
        title: "Practical Experience",
        fields: [
            ["hackathons_participated", "Hackathons participated"],
            ["hackathon_wins", "Hackathon wins / finalist finishes"],
            ["prior_internship", "Prior internship / training"],
            ["position_of_responsibility", "Position of responsibility"],
        ],
    },
    {
        title: "Communication & Aptitude",
        fields: [
            ["english_communication", "English communication"],
            ["aptitude_preparedness", "Quantitative aptitude"],
            ["active_backlogs", "Active backlogs"],
            ["mock_interviews", "Mock interviews"],
        ],
    },
];

function formatProfileValue(key, value) {
    if (value === null || value === undefined || value === "") {
        return "Not provided";
    }

    if (key === "has_diploma") {
        return Number(value) === 1 || value === true ? "Yes" : "No";
    }

    if (
        key === "tenth_percentage" ||
        key === "twelfth_percentage" ||
        key === "diploma_percentage"
    ) {
        return `${value}%`;
    }

    if (key === "cgpa") {
        return `${value} / 10`;
    }

    return String(value);
}

function SubmittedProfile({ profile, predictedLabel, isSuccess }) {
    const [isOpen, setIsOpen] = useState(false);

    return (
        <div className="w-full">
            <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                <div className="min-w-0">
                    <p className="text-sm text-slate-400">Predicted outcome</p>
                    <h2
                        className={`mt-2 text-2xl font-bold ${isSuccess
                            ? "text-emerald-400"
                            : "text-amber-400"
                            }`}
                    >
                        {predictedLabel}
                    </h2>
                </div>

                <button
                    type="button"
                    onClick={() => setIsOpen((open) => !open)}
                    aria-expanded={isOpen}
                    aria-controls="submitted-student-profile"
                    className="inline-flex shrink-0 items-center justify-center gap-2 self-start rounded-lg border border-slate-700 bg-slate-800/80 px-3 py-2 text-sm font-medium text-slate-200 transition hover:border-blue-500 hover:bg-slate-800"
                >
                    <span aria-hidden="true">▤</span>
                    Submitted Student Profile
                    <span className="rounded-full bg-slate-700 px-2 py-0.5 text-xs text-slate-300">
                        22 fields
                    </span>
                    <span aria-hidden="true" className="text-slate-400">
                        {isOpen ? "⌃" : "⌄"}
                    </span>
                </button>
            </div>

            {isOpen && (
                <div
                    id="submitted-student-profile"
                    className="mt-4 rounded-xl border border-slate-700 bg-slate-950 p-4 sm:p-5"
                >
                    {!profile ? (
                        <p className="text-sm leading-6 text-slate-400">
                            Submitted profile details are unavailable for this older
                            prediction because the original values were not stored.
                        </p>
                    ) : (
                        <div className="grid gap-5 sm:grid-cols-2">
                            {PROFILE_GROUPS.map((group) => (
                                <section key={group.title}>
                                    <h3 className="mb-3 text-sm font-semibold text-blue-300">
                                        {group.title}
                                    </h3>
                                    <dl className="space-y-3">
                                        {group.fields.map(([key, label]) => (
                                            <div
                                                key={key}
                                                className="flex items-start justify-between gap-4 border-b border-slate-800 pb-2 last:border-0"
                                            >
                                                <dt className="text-xs leading-5 text-slate-400">
                                                    {label}
                                                </dt>
                                                <dd className="max-w-[60%] break-words text-right text-xs font-medium leading-5 text-slate-200">
                                                    {formatProfileValue(key, profile[key])}
                                                </dd>
                                            </div>
                                        ))}
                                    </dl>
                                </section>
                            ))}
                        </div>
                    )}
                </div>
            )}
        </div>
    );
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

function formatPercentage(value) {
    const number = Number(value);

    if (!Number.isFinite(number)) {
        return "N/A";
    }

    return `${(number * 100).toFixed(2)}%`;
}

function formatTechnicalNumber(value, digits = 5) {
    const number = Number(value);

    if (!Number.isFinite(number)) {
        return "Not available";
    }

    return number.toFixed(digits);
}

function getFeatureLabel(feature) {
    return FEATURE_LABELS[feature] || feature || "Other profile factor";
}

function getFeatureDescription(feature, positive) {
    const label = getFeatureLabel(feature);
    const description = FEATURE_DESCRIPTIONS[label];

    if (description) {
        return description;
    }

    return positive
        ? "The model associated this profile factor with a higher internship-success estimate for this prediction."
        : "The model associated this profile factor with a lower internship-success estimate for this prediction.";
}

function ContributionSection({ title, contributions, positive }) {
    if (!Array.isArray(contributions) || contributions.length === 0) {
        return (
            <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
                <h3
                    className={`text-base font-semibold ${positive ? "text-emerald-400" : "text-amber-400"
                        }`}
                >
                    {title}
                </h3>
                <p className="mt-3 text-sm text-slate-400">
                    No factors in this category were saved for this prediction.
                </p>
            </section>
        );
    }

    return (
        <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5">
            <h3
                className={`mb-4 text-base font-semibold ${positive ? "text-emerald-400" : "text-amber-400"
                    }`}
            >
                {title}
            </h3>

            <div className="space-y-3">
                {contributions.map((item, index) => {
                    const feature = item?.feature;
                    const label = getFeatureLabel(feature);

                    return (
                        <article
                            key={`${feature || "factor"}-${index}`}
                            className="rounded-xl border border-slate-800 bg-slate-950/70 p-4"
                        >
                            <div className="flex items-start gap-3">
                                <span
                                    className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-full ${positive
                                        ? "bg-emerald-500/10 text-emerald-400"
                                        : "bg-amber-500/10 text-amber-400"
                                        }`}
                                    aria-hidden="true"
                                >
                                    {positive ? "↗" : "↘"}
                                </span>

                                <div>
                                    <h4 className="text-sm font-semibold text-white">
                                        {label}
                                    </h4>

                                    <p className="mt-1 text-sm leading-6 text-slate-400">
                                        {getFeatureDescription(feature, positive)}
                                    </p>

                                    <p
                                        className={`mt-2 text-xs font-medium ${positive
                                            ? "text-emerald-400"
                                            : "text-amber-400"
                                            }`}
                                    >
                                        {positive
                                            ? "Supported the model's success estimate"
                                            : "Reduced the model's success estimate"}
                                    </p>
                                </div>
                            </div>
                        </article>
                    );
                })}
            </div>
        </section>
    );
}

function TechnicalExplanation({ explanation }) {
    if (!explanation) return null;

    const contributions =
        explanation.all_feature_contributions ?? [];

    return (
        <details className="rounded-2xl border border-slate-800 bg-slate-900">
            <summary className="cursor-pointer px-5 py-4 text-sm font-semibold text-slate-200">
                View technical SHAP details
                <span className="ml-2 font-normal text-slate-500">
                    (optional)
                </span>
            </summary>

            <div className="border-t border-slate-800 p-5">
                <p className="text-sm leading-6 text-slate-400">
                    This section is intended for technical review. SHAP values
                    explain how the model arrived at its estimate; they are not
                    percentages, marks, or causal effects.
                </p>

                <div className="mt-4 grid gap-3 sm:grid-cols-2">
                    <div className="rounded-lg bg-slate-950/70 p-3">
                        <p className="text-xs text-slate-500">SHAP method</p>
                        <p className="mt-1 text-sm text-slate-200">
                            {explanation.method || "Not recorded"}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-950/70 p-3">
                        <p className="text-xs text-slate-500">Output space</p>
                        <p className="mt-1 text-sm text-slate-200">
                            {explanation.output_space || "Not recorded"}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-950/70 p-3">
                        <p className="text-xs text-slate-500">
                            Base value (log-odds)
                        </p>
                        <p className="mt-1 text-sm text-slate-200">
                            {formatTechnicalNumber(
                                explanation.base_value_log_odds,
                                6
                            )}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-950/70 p-3">
                        <p className="text-xs text-slate-500">
                            Model decision score (log-odds)
                        </p>
                        <p className="mt-1 text-sm text-slate-200">
                            {formatTechnicalNumber(
                                explanation.model_decision_score_log_odds,
                                6
                            )}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-950/70 p-3 sm:col-span-2">
                        <p className="text-xs text-slate-500">
                            Reconstruction error
                        </p>
                        <p className="mt-1 text-sm text-slate-200">
                            {Number.isFinite(
                                Number(explanation.reconstruction_error)
                            )
                                ? Number(
                                    explanation.reconstruction_error
                                ).toExponential(3)
                                : "Not available"}
                        </p>
                    </div>
                </div>

                <div className="mt-5">
                    <h4 className="mb-3 text-sm font-semibold text-white">
                        Individual feature contributions
                    </h4>

                    {contributions.length === 0 ? (
                        <p className="text-sm text-slate-400">
                            No individual contributions were saved.
                        </p>
                    ) : (
                        <div className="space-y-2">
                            {contributions.map((item, index) => {
                                const contribution = Number(item.contribution);

                                return (
                                    <div
                                        key={`${item.feature || "feature"}-${index}`}
                                        className="flex items-start justify-between gap-4 rounded-lg border border-slate-800 p-3"
                                    >
                                        <span className="text-sm text-slate-300">
                                            {getFeatureLabel(item.feature)}
                                        </span>

                                        <span
                                            className={`shrink-0 text-sm font-semibold ${Number.isFinite(contribution) &&
                                                contribution >= 0
                                                ? "text-emerald-400"
                                                : "text-amber-400"
                                                }`}
                                        >
                                            {formatTechnicalNumber(
                                                contribution,
                                                5
                                            )}
                                        </span>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>

                <p className="mt-5 text-xs leading-5 text-slate-500">
                    Positive SHAP values move the model output towards
                    internship success; negative values move it away. These
                    values describe model behaviour, not real-world causes.
                </p>
            </div>
        </details>
    );
}

function PredictionReport() {
    const { predictionId } = useParams();
    const { token } = useAuth();

    const [prediction, setPrediction] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        let active = true;

        async function loadReport() {
            const id = Number(predictionId);

            if (!Number.isSafeInteger(id) || id <= 0) {
                setError("The prediction ID in this URL is invalid.");
                setLoading(false);
                setPrediction(null);
                return;
            }

            setLoading(true);
            setError("");
            setPrediction(null);

            try {
                const response = await apiRequest(`/predictions/${id}`, {
                    token,
                });

                if (active) {
                    setPrediction(response);
                }
            } catch (err) {
                if (active) {
                    setError(
                        err.message ||
                        "Unable to load this prediction report."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        loadReport();

        return () => {
            active = false;
        };
    }, [predictionId, token]);

    if (loading) {
        return (
            <main className="flex min-h-screen items-center justify-center bg-slate-950 px-4 text-slate-300">
                Loading saved prediction report...
            </main>
        );
    }

    if (error || !prediction) {
        return (
            <main className="min-h-screen bg-slate-950 px-4 py-10 text-white sm:px-6">
                <div className="mx-auto max-w-5xl">
                    <Link
                        to="/prediction-history"
                        className="mb-6 inline-flex rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:bg-slate-800 hover:text-white"
                    >
                        ← Back to Prediction History
                    </Link>

                    <section
                        role="alert"
                        className="rounded-2xl border border-red-500/30 bg-red-500/10 p-6"
                    >
                        <h1 className="text-xl font-semibold text-red-300">
                            Unable to display report
                        </h1>
                        <p className="mt-2 text-sm leading-6 text-red-200">
                            {error || "Report not found or no longer available."}
                        </p>
                    </section>
                </div>
            </main>
        );
    }

    const explanation = prediction.explanation;
    const isSuccess = prediction.predicted_class === 1;

    return (
        <main className="min-h-screen bg-slate-950 px-4 py-10 text-white sm:px-6">
            <div className="mx-auto max-w-5xl">
                <Link
                    to="/prediction-history"
                    className="mb-6 inline-flex items-center gap-2 rounded-lg border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 transition hover:border-blue-500 hover:bg-slate-800 hover:text-white"
                >
                    ← Back to Prediction History
                </Link>

                <header className="mb-8">
                    <p className="text-sm font-medium text-blue-400">
                        Saved Prediction Report
                    </p>

                    <h1 className="mt-2 text-3xl font-bold tracking-tight">
                        Internship Prediction Report
                    </h1>

                    <p className="mt-2 text-sm text-slate-400">
                        Prediction #{prediction.prediction_id} ·{" "}
                        {formatDate(prediction.created_at)}
                    </p>
                </header>

                <section className="rounded-2xl border border-slate-800 bg-slate-900 p-5 sm:p-6">
                    <SubmittedProfile
                        profile={prediction.submitted_profile}
                        predictedLabel={prediction.predicted_label}
                        isSuccess={isSuccess}
                    />

                    <div className="mt-5 grid gap-3 sm:grid-cols-2">
                        <div className="rounded-xl bg-slate-800/80 p-4">
                            <p className="text-sm text-slate-400">
                                Internship success probability
                            </p>
                            <p className="mt-2 text-2xl font-bold text-emerald-400">
                                {formatPercentage(
                                    prediction.internship_success_probability
                                )}
                            </p>
                        </div>

                        <div className="rounded-xl bg-slate-800/80 p-4">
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

                    <div className="mt-5 grid gap-3 text-sm text-slate-400 sm:grid-cols-3">
                        <p>
                            <span className="text-slate-500">
                                Classification threshold:
                            </span>
                            <br />
                            <span className="mt-1 inline-block text-slate-200">
                                {formatPercentage(
                                    prediction.classification_threshold
                                )}
                            </span>
                        </p>

                        <p>
                            <span className="text-slate-500">Model:</span>
                            <br />
                            <span className="mt-1 inline-block text-slate-200">
                                {prediction.model_name || "Not recorded"}
                            </span>
                        </p>

                        <p>
                            <span className="text-slate-500">
                                Model version:
                            </span>
                            <br />
                            <span className="mt-1 inline-block text-slate-200">
                                {prediction.model_version || "Not recorded"}
                            </span>
                        </p>
                    </div>
                </section>

                <section className="mt-5 rounded-xl border border-amber-500/30 bg-amber-500/5 p-4">
                    <h3 className="text-sm font-semibold text-amber-300">
                        Important limitation
                    </h3>
                    <p className="mt-2 text-sm leading-6 text-amber-200/80">
                        This is an experimental estimate generated using
                        synthetic training data. It is not a guarantee of
                        actual internship selection. Real-world validation is
                        still required.
                    </p>
                </section>

                {explanation ? (
                    <>
                        <section className="mt-8">
                            <div className="mb-4">
                                <h2 className="text-xl font-bold text-white">
                                    What influenced this prediction?
                                </h2>
                                <p className="mt-2 text-sm leading-6 text-slate-400">
                                    The factors below show which parts of the
                                    submitted profile moved the model's estimate
                                    towards or away from internship success.
                                    They describe patterns learned by the model;
                                    they do not prove personal strengths,
                                    weaknesses, or real-world causes.
                                </p>
                            </div>

                            <div className="grid gap-4 lg:grid-cols-2">
                                <ContributionSection
                                    title="Factors supporting the success estimate"
                                    contributions={
                                        explanation.top_positive_contributions
                                    }
                                    positive
                                />

                                <ContributionSection
                                    title="Factors lowering the success estimate"
                                    contributions={
                                        explanation.top_negative_contributions
                                    }
                                    positive={false}
                                />
                            </div>
                        </section>

                        {prediction.predicted_class === 0 && (
                            <p className="mt-4 rounded-xl border border-slate-800 bg-slate-900 p-4 text-sm leading-6 text-slate-400">
                                Some factors may still support internship
                                success. However, the combined model estimate
                                remained below the classification threshold for
                                this prediction.
                            </p>
                        )}

                        <div className="mt-6">
                            <TechnicalExplanation explanation={explanation} />
                        </div>
                    </>
                ) : (
                    <section className="mt-6 rounded-2xl border border-slate-800 bg-slate-900 p-5">
                        <h2 className="font-semibold text-white">
                            Explanation unavailable
                        </h2>
                        <p className="mt-2 text-sm leading-6 text-slate-400">
                            No model explanation was saved with this prediction.
                            The predicted outcome and probabilities above are
                            still available.
                        </p>
                    </section>
                )}

                <p className="mt-8 pb-4 text-xs leading-6 text-slate-500">
                    These predictions are experimental estimates based on
                    synthetic training data. They are not guarantees of actual
                    internship outcomes.
                </p>
            </div>
        </main>
    );
}

export default PredictionReport;
