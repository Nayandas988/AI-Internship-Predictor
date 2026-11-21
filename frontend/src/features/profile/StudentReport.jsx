

const FEATURE_INFO = {
    "English Communication & Technical Explanation Confidence": "English communication",
    "Number of Completed Technical Projects on Resume": "Technical projects",
    "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": "Core computer science fundamentals",
    "GitHub Activity & Version Control Usage": "GitHub activity",
    "Highest Complexity Level of Your Best Project": "Project complexity",
    "CGPA": "Academic performance",
    "Quantitative Aptitude & Logical Reasoning Preparedness": "Quantitative aptitude",
    "Active Backlogs": "Active backlogs",
    "Highest Contest Rating / Competitive Programming Level": "Competitive programming",
    "Number of Hackathons or Coding Competitions Participated In": "Hackathon participation",
    "Hackathon / Technical Competition Wins or Finalist Finishes": "Competition achievements",
    "Prior Mini-Internship / Industrial Training / Research Internship": "Previous practical experience",
    "Number of Mock Interviews Taken": "Mock interview practice",
    "Number of Relevant Technical Certifications Completed": "Technical certifications",
    "Position of Responsibility": "Leadership and responsibility",
    "Graduation Year": "Graduation timeline",
    "Department": "Academic department",
    "Primary Target Roles": "Target job role",
    "12th Percentage": "Class 12 academic record",
    "10th Percentage": "Class 10 academic record",
};

function getFeatureName(feature) {
    return FEATURE_INFO[feature] || feature;
}

function SignalCard({ item, positive }) {
    return (
        <article className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
            <div className="flex items-start gap-3">
                <span
                    aria-hidden="true"
                    className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold ${positive
                        ? "bg-green-500/10 text-green-400"
                        : "bg-amber-500/10 text-amber-400"
                        }`}
                >
                    {positive ? "+" : "−"}
                </span>

                <div className="min-w-0">
                    <h4 className="font-semibold text-white">
                        {getFeatureName(item.feature)}
                    </h4>
                    <p className="mt-1.5 text-sm leading-5 text-slate-400">
                        {positive
                            ? "This information moved the model's prediction towards internship success."
                            : "This information moved the model's prediction away from internship success."}
                    </p>
                </div>
            </div>
        </article>
    );
}

function getRecommendations(profile = {}) {
    const recommendations = [];

    const add = (id, title, description) => {
        recommendations.push({ id, title, description });
    };

    const projects = String(profile.completed_projects ?? "");
    if (["0", "1"].includes(projects)) {
        add(
            "projects",
            "Build practical projects",
            "Work on an independently developed project that solves a clear problem. Document your work and explain the decisions you made."
        );
    } else if (["2", "3"].includes(projects)) {
        add(
            "projects",
            "Strengthen your project portfolio",
            "Improve the quality of your existing projects. Add clear documentation, testing, and deployment where appropriate."
        );
    }

    const complexity = String(profile.project_complexity ?? "");
    if (
        complexity.includes("Level 1") ||
        complexity.includes("Level 2") ||
        complexity.includes("No completed project")
    ) {
        add(
            "complexity",
            "Develop a project independently",
            "Move beyond guided tutorials by designing and implementing a solution to a problem you understand."
        );
    }

    const core = Number(profile.core_cs_fundamentals);
    if (Number.isFinite(core) && core <= 3) {
        add(
            "fundamentals",
            "Revise core CS fundamentals",
            "Practise DBMS, operating systems, computer networks, and object-oriented programming. Prepare to explain concepts in your own words."
        );
    }

    const english = Number(profile.english_communication);
    if (Number.isFinite(english) && english <= 3) {
        add(
            "communication",
            "Practise technical communication",
            "Explain one technical topic aloud each day. Practise project explanations and take part in mock interviews."
        );
    }

    const aptitude = Number(profile.aptitude_preparedness);
    if (Number.isFinite(aptitude) && aptitude <= 3) {
        add(
            "aptitude",
            "Practise aptitude regularly",
            "Set aside time for quantitative aptitude and logical reasoning. Review mistakes instead of only counting solved questions."
        );
    }

    const github = String(profile.github_activity ?? "");
    if (
        github.includes("No GitHub") ||
        github.includes("Empty") ||
        github.includes("college assignments")
    ) {
        add(
            "github",
            "Improve your GitHub portfolio",
            "Publish complete projects with meaningful commit history and useful README files. Keep your repositories organised."
        );
    }

    const backlogs = String(profile.active_backlogs ?? "");
    if (backlogs === "1" || backlogs === "2" || backlogs === "3 or more") {
        add(
            "backlogs",
            "Prioritise pending academic subjects",
            "Create a realistic study plan to clear pending subjects while continuing to practise role-relevant technical skills."
        );
    }

    const mocks = String(profile.mock_interviews ?? "");
    if (mocks === "0" || mocks === "1-2") {
        add(
            "mock-interviews",
            "Get more interview practice",
            "Schedule mock interviews and review your technical explanations, problem-solving approach, and communication after each session."
        );
    }

    const prior = String(profile.prior_internship ?? "");
    if (prior === "None") {
        add(
            "experience",
            "Seek practical experience",
            "Explore relevant training, research, open-source contributions, or internship opportunities. Record what you learn and build."
        );
    }

    const cgpa = Number(profile.cgpa);
    if (Number.isFinite(cgpa) && cgpa < 7) {
        add(
            "academics",
            "Strengthen academic consistency",
            "Focus on understanding core subjects and maintaining consistent academic performance."
        );
    }

    return recommendations.slice(0, 4);
}

function TechnicalDetails({ explanation, allItems }) {
    return (
        <details className="overflow-hidden rounded-xl border border-slate-700 bg-slate-950/50">
            <summary className="cursor-pointer px-5 py-4 text-sm font-medium text-slate-300 hover:text-white">
                View technical SHAP details
            </summary>

            <div className="space-y-5 border-t border-slate-800 p-5">
                <p className="text-sm leading-6 text-slate-400">
                    SHAP contributions explain how the model's input features
                    influenced its output. Values are in log-odds, not
                    percentage points.
                </p>

                <div className="grid gap-3 sm:grid-cols-2">
                    <div className="rounded-lg bg-slate-900 p-4">
                        <p className="text-xs text-slate-500">Base value (log-odds)</p>
                        <p className="mt-1 font-semibold text-white">
                            {Number(explanation.base_value_log_odds).toFixed(6)}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-900 p-4">
                        <p className="text-xs text-slate-500">Decision score (log-odds)</p>
                        <p className="mt-1 font-semibold text-white">
                            {Number(explanation.model_decision_score_log_odds).toFixed(6)}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-900 p-4">
                        <p className="text-xs text-slate-500">Reconstruction error</p>
                        <p className="mt-1 font-semibold text-white">
                            {Number(explanation.reconstruction_error).toExponential(3)}
                        </p>
                    </div>

                    <div className="rounded-lg bg-slate-900 p-4">
                        <p className="text-xs text-slate-500">Explanation method</p>
                        <p className="mt-1 font-semibold text-white">
                            {explanation.method || "SHAP"}
                        </p>
                    </div>
                </div>

                <div>
                    <h4 className="mb-3 font-semibold text-white">
                        All model feature contributions
                    </h4>

                    <div className="overflow-x-auto">
                        <table className="w-full min-w-[420px] text-left text-sm">
                            <thead>
                                <tr className="border-b border-slate-700 text-slate-400">
                                    <th className="py-3 pr-4">Feature</th>
                                    <th className="py-3 text-right">SHAP contribution</th>
                                </tr>
                            </thead>
                            <tbody>
                                {allItems.map((item, index) => (
                                    <tr
                                        key={`${item.feature}-${index}`}
                                        className="border-b border-slate-800"
                                    >
                                        <td className="py-3 pr-4 text-slate-300">
                                            {getFeatureName(item.feature)}
                                        </td>
                                        <td
                                            className={`py-3 text-right font-mono ${Number(item.contribution) >= 0
                                                ? "text-green-400"
                                                : "text-red-400"
                                                }`}
                                        >
                                            {Number(item.contribution) > 0 ? "+" : ""}
                                            {Number(item.contribution).toFixed(6)}
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    </div>
                </div>

                <p className="text-xs leading-5 text-slate-500">
                    Positive contributions move the model towards predicting
                    internship success. Negative contributions move it away.
                    Neither establishes a causal effect.
                </p>
            </div>
        </details>
    );
}

function StudentReport({ prediction, profile }) {
    const explanation = prediction?.explanation;

    if (!explanation) {
        return (
            <section className="mt-8 rounded-xl border border-slate-700 bg-slate-900 p-6">
                <h2 className="text-xl font-semibold text-white">
                    Your personal report
                </h2>
                <p className="mt-3 text-sm text-slate-400">
                    The prediction was generated, but its explanation is unavailable.
                </p>
            </section>
        );
    }

    const positiveItems = Array.isArray(explanation.top_positive_contributions)
        ? explanation.top_positive_contributions
            .filter((item) =>
                item &&
                typeof item.feature === "string" &&
                Number.isFinite(Number(item.contribution)) &&
                Number(item.contribution) > 0
            )
            .slice(0, 3)
        : [];

    const negativeItems = Array.isArray(explanation.top_negative_contributions)
        ? explanation.top_negative_contributions
            .filter((item) =>
                item &&
                typeof item.feature === "string" &&
                Number.isFinite(Number(item.contribution)) &&
                Number(item.contribution) < 0
            )
            .slice(0, 3)
        : [];

    const allItems = Array.isArray(explanation.all_feature_contributions)
        ? explanation.all_feature_contributions
            .filter((item) =>
                item &&
                typeof item.feature === "string" &&
                Number.isFinite(Number(item.contribution))
            )
            .sort(
                (a, b) =>
                    Math.abs(Number(b.contribution)) -
                    Math.abs(Number(a.contribution))
            )
        : [];

    const recommendations = getRecommendations(profile);

    return (
        <section className="mt-8 space-y-7 rounded-2xl border border-slate-700 bg-slate-900 p-6 sm:p-8">
            <header>
                <p className="text-xs font-semibold uppercase tracking-wider text-blue-400">
                    Your personal report
                </p>
                <h2 className="mt-2 text-2xl font-bold text-white">
                    Understanding your prediction
                </h2>
                <p className="mt-2 text-sm leading-6 text-slate-400">
                    These are the main factors that influenced the model's
                    assessment of your submitted profile.
                </p>
            </header>

            <div className="rounded-xl border border-slate-700 bg-slate-950/60 p-4">
                <h3 className="font-semibold text-white">
                    Your prediction at a glance
                </h3>
                <p className="mt-2 text-sm leading-6 text-slate-400">
                    The model assessed your profile as{" "}
                    <strong className="text-slate-200">
                        {prediction.predicted_label}
                    </strong>
                    . The factors below show which inputs moved its prediction
                    in either direction.
                </p>
            </div>

            {positiveItems.length > 0 && (
                <div className="space-y-3">
                    <div>
                        <h3 className="text-lg font-semibold text-green-400">
                            What supported your prediction?
                        </h3>
                        <p className="mt-1 text-sm text-slate-400">
                            These factors moved the model towards predicting internship success.
                        </p>
                    </div>

                    <div className="grid gap-3 md:grid-cols-2">
                        {positiveItems.map((item, index) => (
                            <SignalCard
                                key={`${item.feature}-${index}`}
                                item={item}
                                positive
                            />
                        ))}
                    </div>
                </div>
            )}

            {negativeItems.length > 0 && (
                <div className="space-y-3">
                    <div>
                        <h3 className="text-lg font-semibold text-amber-400">
                            What could you work on?
                        </h3>
                        <p className="mt-1 text-sm text-slate-400">
                            These factors moved the model away from predicting internship success.
                            They are not proof of personal weaknesses.
                        </p>
                    </div>

                    <div className="grid gap-3 md:grid-cols-2">
                        {negativeItems.map((item, index) => (
                            <SignalCard
                                key={`${item.feature}-${index}`}
                                item={item}
                                positive={false}
                            />
                        ))}
                    </div>
                </div>
            )}

            {recommendations.length > 0 && (
                <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-5">
                    <h3 className="text-base font-semibold text-white">
                        Suggested development activities
                    </h3>
                    <p className="mt-1 text-sm text-slate-400">
                        Based on the information you entered in your profile,
                        here are some practical activities to consider.
                    </p>

                    <ol className="mt-4 space-y-4">
                        {recommendations.map((item, index) => (
                            <li key={item.id} className="flex gap-3">
                                <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-blue-500/15 text-xs font-semibold text-blue-300">
                                    {index + 1}
                                </span>
                                <div>
                                    <h4 className="text-sm font-semibold text-white">
                                        {item.title}
                                    </h4>
                                    <p className="mt-1 text-sm leading-5 text-slate-400">
                                        {item.description}
                                    </p>
                                </div>
                            </li>
                        ))}
                    </ol>
                </div>
            )}

            {recommendations.length === 0 && (
                <div className="rounded-xl border border-slate-700 bg-slate-950/50 p-4">
                    <h3 className="font-semibold text-white">
                        Suggested development activities
                    </h3>
                    <p className="mt-2 text-sm text-slate-400">
                        Your submitted profile does not currently trigger
                        any of the predefined development suggestions.
                        Continue strengthening your skills and practical
                        experience.
                    </p>
                </div>
            )}

            <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-4">
                <h3 className="text-sm font-semibold text-amber-300">
                    Important to understand
                </h3>
                <p className="mt-2 text-sm leading-6 text-amber-200/80">
                    Model explanations describe patterns learned from
                    synthetic training data. They do not prove that changing
                    a particular factor will change your real internship
                    outcome. The recommendations are general guidance,
                    not guaranteed ways to improve your prediction.
                </p>
            </div>

            {allItems.length > 0 && (
                <TechnicalDetails
                    explanation={explanation}
                    allItems={allItems}
                />
            )}
        </section>
    );
}

export default StudentReport;


// const FEATURE_INFO = {
//     "English Communication & Technical Explanation Confidence": {
//         name: "English communication",
//         positive: "Your communication-related input supported the model's prediction.",
//         negative: "Your communication-related input moved the model's prediction away from success.",
//         suggestion: "Practise explaining technical concepts aloud, participate in mock interviews, and work on clear professional communication.",
//     },
//     "Number of Completed Technical Projects on Resume": {
//         name: "Technical projects",
//         positive: "Your project-related input supported the model's prediction.",
//         negative: "Your project-related input moved the model's prediction away from success.",
//         suggestion: "Build complete projects that solve real problems. Focus on clean code, documentation, GitHub repositories, and deployment where appropriate.",
//     },
//     "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)": {
//         name: "Core computer science fundamentals",
//         positive: "Your fundamentals-related input supported the model's prediction.",
//         negative: "Your fundamentals-related input moved the model's prediction away from success.",
//         suggestion: "Revise DBMS, operating systems, computer networks, and object-oriented programming. Practise explaining concepts and solving interview questions.",
//     },
//     "GitHub Activity & Version Control Usage": {
//         name: "GitHub activity",
//         positive: "Your GitHub-related input supported the model's prediction.",
//         negative: "Your GitHub-related input moved the model's prediction away from success.",
//         suggestion: "Maintain organised repositories, write useful README files, make meaningful commits, and publish completed projects.",
//     },
//     "Highest Complexity Level of Your Best Project": {
//         name: "Project complexity",
//         positive: "Your project-complexity input supported the model's prediction.",
//         negative: "Your project-complexity input moved the model's prediction away from success.",
//         suggestion: "Try building a project that solves a specific problem independently. Focus on implementation quality rather than adding unnecessary technologies.",
//     },
//     "CGPA": {
//         name: "Academic performance",
//         positive: "Your CGPA-related input supported the model's prediction.",
//         negative: "Your CGPA-related input moved the model's prediction away from success.",
//         suggestion: "Maintain consistent academic performance and strengthen subjects relevant to your target internship roles.",
//     },
//     "Quantitative Aptitude & Logical Reasoning Preparedness": {
//         name: "Quantitative aptitude",
//         positive: "Your aptitude-related input supported the model's prediction.",
//         negative: "Your aptitude-related input moved the model's prediction away from success.",
//         suggestion: "Practise quantitative aptitude, logical reasoning, and timed problem-solving questions regularly.",
//     },
//     "Active Backlogs": {
//         name: "Active backlogs",
//         positive: "Your backlog-related input supported the model's prediction.",
//         negative: "Your backlog-related input moved the model's prediction away from success.",
//         suggestion: "Prioritise clearing pending academic subjects and strengthen the fundamentals behind them.",
//     },
//     "Highest Contest Rating / Competitive Programming Level": {
//         name: "Competitive programming",
//         positive: "Your competitive-programming input supported the model's prediction.",
//         negative: "Your competitive-programming input moved the model's prediction away from success.",
//         suggestion: "Practise data structures and algorithms consistently. Focus on understanding solutions rather than chasing ratings.",
//     },
//     "Number of Hackathons or Coding Competitions Participated In": {
//         name: "Hackathon participation",
//         positive: "Your participation-related input supported the model's prediction.",
//         negative: "Your participation-related input moved the model's prediction away from success.",
//         suggestion: "Consider participating in relevant coding competitions and hackathons to practise collaboration and problem-solving.",
//     },
//     "Hackathon / Technical Competition Wins or Finalist Finishes": {
//         name: "Competition achievements",
//         positive: "Your competition-achievement input supported the model's prediction.",
//         negative: "Your competition-achievement input moved the model's prediction away from success.",
//         suggestion: "Work on solving practical problems and document meaningful competition achievements in your portfolio.",
//     },
//     "Prior Mini-Internship / Industrial Training / Research Internship": {
//         name: "Previous practical experience",
//         positive: "Your prior-experience input supported the model's prediction.",
//         negative: "Your prior-experience input moved the model's prediction away from success.",
//         suggestion: "Look for relevant practical training, research opportunities, or internships. Document the work and skills you actually develop.",
//     },
//     "Number of Mock Interviews Taken": {
//         name: "Mock interview practice",
//         positive: "Your mock-interview input supported the model's prediction.",
//         negative: "Your mock-interview input moved the model's prediction away from success.",
//         suggestion: "Schedule mock interviews and review your answers, technical explanations, and problem-solving approach after each session.",
//     },
//     "Number of Relevant Technical Certifications Completed": {
//         name: "Technical certifications",
//         positive: "Your certification-related input supported the model's prediction.",
//         negative: "Your certification-related input moved the model's prediction away from success.",
//         suggestion: "Choose relevant certifications that support your target role, and make sure you can demonstrate the skills they cover.",
//     },
//     "Position of Responsibility": {
//         name: "Leadership and responsibility",
//         positive: "Your responsibility-related input supported the model's prediction.",
//         negative: "Your responsibility-related input moved the model's prediction away from success.",
//         suggestion: "Look for opportunities to contribute to teams, coordinate activities, and take responsibility for meaningful work.",
//     },
//     "Graduation Year": {
//         name: "Graduation timeline",
//         positive: "Your graduation-year input supported the model's prediction.",
//         negative: "Your graduation-year input moved the model's prediction away from success.",
//     },
//     "Department": {
//         name: "Academic department",
//         positive: "Your department-related input supported the model's prediction.",
//         negative: "Your department-related input moved the model's prediction away from success.",
//     },
//     "Primary Target Roles": {
//         name: "Target job role",
//         positive: "Your selected target role supported the model's prediction.",
//         negative: "Your selected target role moved the model's prediction away from success.",
//     },
//     "12th Percentage": {
//         name: "Class 12 academic record",
//         positive: "Your Class 12 input supported the model's prediction.",
//         negative: "Your Class 12 input moved the model's prediction away from success.",
//     },
//     "10th Percentage": {
//         name: "Class 10 academic record",
//         positive: "Your Class 10 input supported the model's prediction.",
//         negative: "Your Class 10 input moved the model's prediction away from success.",
//     },
// };

// function getFeatureInfo(feature) {
//     return (
//         FEATURE_INFO[feature] || {
//             name: feature,
//             positive: "This information supported the model's prediction.",
//             negative: "This information moved the model's prediction away from success.",
//         }
//     );
// }

// function SignalCard({ item, positive }) {
//     const info = getFeatureInfo(item.feature);

//     return (
//         <article className="rounded-xl border border-slate-800 bg-slate-950/60 p-5">
//             <div className="flex items-start gap-3">
//                 <span
//                     className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full ${positive
//                             ? "bg-green-500/10 text-green-400"
//                             : "bg-amber-500/10 text-amber-400"
//                         }`}
//                     aria-hidden="true"
//                 >
//                     {positive ? "✓" : "!"}
//                 </span>

//                 <div className="min-w-0">
//                     <h4 className="font-semibold text-white">
//                         {info.name}
//                     </h4>

//                     <p className="mt-2 text-sm leading-6 text-slate-400">
//                         {positive ? info.positive : info.negative}
//                     </p>
//                 </div>
//             </div>
//         </article>
//     );
// }

// function TechnicalDetails({ explanation, allItems }) {
//     return (
//         <details className="overflow-hidden rounded-xl border border-slate-700 bg-slate-950/50">
//             <summary className="cursor-pointer px-5 py-4 font-medium text-slate-300 hover:text-white">
//                 View technical SHAP details
//             </summary>

//             <div className="space-y-5 border-t border-slate-800 p-5">
//                 <p className="text-sm leading-6 text-slate-400">
//                     These values explain the contribution of each original
//                     model feature. SHAP output is measured in log-odds,
//                     not percentage points.
//                 </p>

//                 <div className="grid gap-3 sm:grid-cols-2">
//                     <div className="rounded-lg bg-slate-900 p-4">
//                         <p className="text-xs text-slate-500">
//                             Base value (log-odds)
//                         </p>
//                         <p className="mt-1 font-semibold text-white">
//                             {Number(explanation.base_value_log_odds).toFixed(6)}
//                         </p>
//                     </div>

//                     <div className="rounded-lg bg-slate-900 p-4">
//                         <p className="text-xs text-slate-500">
//                             Decision score (log-odds)
//                         </p>
//                         <p className="mt-1 font-semibold text-white">
//                             {Number(explanation.model_decision_score_log_odds).toFixed(6)}
//                         </p>
//                     </div>

//                     <div className="rounded-lg bg-slate-900 p-4">
//                         <p className="text-xs text-slate-500">
//                             Reconstruction error
//                         </p>
//                         <p className="mt-1 font-semibold text-white">
//                             {Number(explanation.reconstruction_error).toExponential(3)}
//                         </p>
//                     </div>

//                     <div className="rounded-lg bg-slate-900 p-4">
//                         <p className="text-xs text-slate-500">
//                             Explanation method
//                         </p>
//                         <p className="mt-1 font-semibold text-white">
//                             {explanation.method || "SHAP"}
//                         </p>
//                     </div>
//                 </div>

//                 <div>
//                     <h4 className="mb-3 font-semibold text-white">
//                         All model feature contributions
//                     </h4>

//                     <div className="overflow-x-auto">
//                         <table className="w-full min-w-[420px] text-left text-sm">
//                             <thead>
//                                 <tr className="border-b border-slate-700 text-slate-400">
//                                     <th className="py-3 pr-4">Feature</th>
//                                     <th className="py-3 text-right">SHAP contribution</th>
//                                 </tr>
//                             </thead>

//                             <tbody>
//                                 {allItems.map((item, index) => (
//                                     <tr
//                                         key={`${item.feature}-${index}`}
//                                         className="border-b border-slate-800"
//                                     >
//                                         <td className="py-3 pr-4 text-slate-300">
//                                             {getFeatureInfo(item.feature).name}
//                                         </td>

//                                         <td
//                                             className={`py-3 text-right font-mono ${Number(item.contribution) >= 0
//                                                     ? "text-green-400"
//                                                     : "text-red-400"
//                                                 }`}
//                                         >
//                                             {Number(item.contribution) > 0 ? "+" : ""}
//                                             {Number(item.contribution).toFixed(6)}
//                                         </td>
//                                     </tr>
//                                 ))}
//                             </tbody>
//                         </table>
//                     </div>
//                 </div>

//                 <p className="text-xs leading-5 text-slate-500">
//                     Positive contributions push the model towards internship
//                     success. Negative contributions push it towards internship
//                     not secured. These are model associations, not causal effects.
//                 </p>
//             </div>
//         </details>
//     );
// }

// function StudentReport({ prediction }) {
//     const explanation = prediction?.explanation;

//     if (!explanation) {
//         return (
//             <section className="mt-8 rounded-xl border border-slate-700 bg-slate-900 p-6">
//                 <h2 className="text-xl font-semibold text-white">
//                     Your prediction report
//                 </h2>

//                 <p className="mt-3 text-sm text-slate-400">
//                     The prediction was generated, but its explanation
//                     is unavailable.
//                 </p>
//             </section>
//         );
//     }

//     const positiveItems = Array.isArray(
//         explanation.top_positive_contributions
//     )
//         ? explanation.top_positive_contributions
//             .filter(
//                 (item) =>
//                     item &&
//                     typeof item.feature === "string" &&
//                     Number.isFinite(Number(item.contribution)) &&
//                     Number(item.contribution) > 0
//             )
//             .slice(0, 3)
//         : [];

//     const negativeItems = Array.isArray(
//         explanation.top_negative_contributions
//     )
//         ? explanation.top_negative_contributions
//             .filter(
//                 (item) =>
//                     item &&
//                     typeof item.feature === "string" &&
//                     Number.isFinite(Number(item.contribution)) &&
//                     Number(item.contribution) < 0
//             )
//             .slice(0, 3)
//         : [];

//     const allItems = Array.isArray(
//         explanation.all_feature_contributions
//     )
//         ? explanation.all_feature_contributions
//             .filter(
//                 (item) =>
//                     item &&
//                     typeof item.feature === "string" &&
//                     Number.isFinite(Number(item.contribution))
//             )
//             .sort(
//                 (a, b) =>
//                     Math.abs(Number(b.contribution)) -
//                     Math.abs(Number(a.contribution))
//             )
//         : [];

//     const hasContributions = positiveItems.length > 0 || negativeItems.length > 0;

//     const successProbability = Number(
//         prediction.internship_success_probability
//     );

//     const validProbability =
//         Number.isFinite(successProbability) &&
//         successProbability >= 0 &&
//         successProbability <= 1;

//     const recommendations = negativeItems
//         .map((item) => ({
//             feature: item.feature,
//             info: getFeatureInfo(item.feature),
//         }))
//         .filter((item) => item.info.suggestion)
//         .slice(0, 3);

//     return (
//         <section className="mt-8 space-y-7 rounded-2xl border border-slate-700 bg-slate-900 p-6 sm:p-8">
//             <header>
//                 <p className="text-sm font-medium text-blue-400">
//                     YOUR PERSONAL REPORT
//                 </p>

//                 <h2 className="mt-2 text-2xl font-bold text-white">
//                     Understanding your prediction
//                 </h2>

//                 <p className="mt-2 text-sm leading-6 text-slate-400">
//                     Here are the main factors that influenced the model's
//                     assessment of your profile.
//                 </p>
//             </header>

//             {validProbability && (
//                 <div className="rounded-xl border border-slate-700 bg-slate-950/60 p-5">
//                     <p className="text-sm text-slate-400">
//                         Model-estimated internship success score
//                     </p>

//                     <p className="mt-2 text-3xl font-bold text-white">
//                         {(successProbability * 100).toFixed(2)}%
//                     </p>

//                     <p className="mt-2 text-sm text-slate-400">
//                         This is an experimental model score, not a
//                         validated real-world probability.
//                     </p>
//                 </div>
//             )}

//             {!hasContributions && (
//                 <p className="rounded-lg bg-slate-950 p-4 text-sm text-slate-400">
//                     Individual feature contributions are unavailable
//                     for this prediction.
//                 </p>
//             )}

//             {positiveItems.length > 0 && (
//                 <div className="space-y-4">
//                     <div>
//                         <h3 className="text-lg font-semibold text-green-400">
//                             What supported your prediction?
//                         </h3>

//                         <p className="mt-1 text-sm text-slate-400">
//                             These factors moved the model towards predicting
//                             internship success.
//                         </p>
//                     </div>

//                     <div className="grid gap-3 md:grid-cols-2">
//                         {positiveItems.map((item, index) => (
//                             <SignalCard
//                                 key={`${item.feature}-${index}`}
//                                 item={item}
//                                 positive={true}
//                             />
//                         ))}
//                     </div>
//                 </div>
//             )}

//             {negativeItems.length > 0 && (
//                 <div className="space-y-4">
//                     <div>
//                         <h3 className="text-lg font-semibold text-amber-400">
//                             What could you work on?
//                         </h3>

//                         <p className="mt-1 text-sm text-slate-400">
//                             These factors moved the model away from predicting
//                             internship success. They are not proof of personal
//                             weaknesses.
//                         </p>
//                     </div>

//                     <div className="grid gap-3 md:grid-cols-2">
//                         {negativeItems.map((item, index) => (
//                             <SignalCard
//                                 key={`${item.feature}-${index}`}
//                                 item={item}
//                                 positive={false}
//                             />
//                         ))}
//                     </div>
//                 </div>
//             )}

//             {recommendations.length > 0 && (
//                 <div className="rounded-xl border border-blue-500/20 bg-blue-500/5 p-5">
//                     <h3 className="text-lg font-semibold text-white">
//                         Suggested development activities
//                     </h3>

//                     <p className="mt-1 text-sm text-slate-400">
//                         These are general development suggestions based
//                         on the areas highlighted by the model.
//                     </p>

//                     <ul className="mt-4 space-y-4">
//                         {recommendations.map((item) => (
//                             <li
//                                 key={item.feature}
//                                 className="flex gap-3 text-sm leading-6 text-slate-300"
//                             >
//                                 <span className="mt-0.5 text-blue-400">
//                                     →
//                                 </span>

//                                 <span>
//                                     <strong className="text-white">
//                                         {item.info.name}:
//                                     </strong>{" "}
//                                     {item.info.suggestion}
//                                 </span>
//                             </li>
//                         ))}
//                     </ul>
//                 </div>
//             )}

//             <div className="rounded-xl border border-amber-500/20 bg-amber-500/5 p-5">
//                 <h3 className="font-semibold text-amber-300">
//                     Important to understand
//                 </h3>

//                 <p className="mt-2 text-sm leading-6 text-amber-200/80">
//                     These explanations describe how the model used your
//                     submitted information. They do not prove that changing
//                     a particular factor will change your real internship
//                     outcome. The model was trained using synthetic data
//                     and requires real-world validation.
//                 </p>
//             </div>

//             {allItems.length > 0 && (
//                 <TechnicalDetails
//                     explanation={explanation}
//                     allItems={allItems}
//                 />
//             )}
//         </section>
//     );
// }

// export default StudentReport;
