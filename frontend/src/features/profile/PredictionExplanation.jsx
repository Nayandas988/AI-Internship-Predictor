
function ContributionItem({ item, maxMagnitude }) {
    const value = Number(item.contribution);
    const isPositive = value >= 0;

    const width =
        maxMagnitude > 0
            ? Math.max((Math.abs(value) / maxMagnitude) * 100, 1)
            : 0;

    return (
        <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
            <div className="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
                <p className="text-sm font-medium leading-6 text-slate-200">
                    {item.feature}
                </p>

                <span
                    className={`shrink-0 text-sm font-bold tabular-nums ${isPositive ? "text-green-400" : "text-red-400"
                        }`}
                >
                    {isPositive ? "+" : ""}
                    {value.toFixed(4)}
                </span>
            </div>

            <div className="mt-3 h-2 overflow-hidden rounded-full bg-slate-800">
                <div
                    className={`h-full rounded-full transition-all duration-500 ${isPositive ? "bg-green-500" : "bg-red-500"
                        }`}
                    style={{ width: `${width}%` }}
                />
            </div>

            <p className="mt-2 text-xs text-slate-500">
                {isPositive
                    ? "Pushes the model towards internship success"
                    : "Pushes the model towards internship not secured"}
            </p>
        </div>
    );
}

function ContributionGroup({ title, items, positive }) {
    if (!items.length) {
        return null;
    }

    const maxMagnitude = Math.max(
        ...items.map((item) => Math.abs(Number(item.contribution))),
        0
    );

    return (
        <section className="space-y-4">
            <div>
                <h3
                    className={`text-lg font-semibold ${positive ? "text-green-400" : "text-red-400"
                        }`}
                >
                    {title}
                </h3>

                <p className="mt-1 text-sm text-slate-400">
                    {positive
                        ? "Features contributing towards the success prediction."
                        : "Features contributing towards the failure prediction."}
                </p>
            </div>

            <div className="space-y-3">
                {items.map((item, index) => (
                    <ContributionItem
                        key={`${item.feature}-${index}`}
                        item={item}
                        maxMagnitude={maxMagnitude}
                    />
                ))}
            </div>
        </section>
    );
}

function PredictionExplanation({ explanation }) {
    if (!explanation) {
        return (
            <section className="mt-8 rounded-xl border border-slate-700 bg-slate-900 p-6">
                <h2 className="text-xl font-semibold text-white">
                    Prediction Explanation
                </h2>

                <p className="mt-3 text-sm text-slate-400">
                    No explanation is available for this prediction.
                </p>
            </section>
        );
    }

    const positiveItems = Array.isArray(
        explanation.top_positive_contributions
    )
        ? explanation.top_positive_contributions.filter(
            (item) =>
                item &&
                typeof item.feature === "string" &&
                Number.isFinite(Number(item.contribution))
        )
        : [];

    const negativeItems = Array.isArray(
        explanation.top_negative_contributions
    )
        ? explanation.top_negative_contributions.filter(
            (item) =>
                item &&
                typeof item.feature === "string" &&
                Number.isFinite(Number(item.contribution))
        )
        : [];

    const allItems = Array.isArray(
        explanation.all_feature_contributions
    )
        ? explanation.all_feature_contributions
            .filter(
                (item) =>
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

    const maxMagnitude = Math.max(
        ...allItems.map((item) => Math.abs(Number(item.contribution))),
        0
    );

    return (
        <section className="mt-8 space-y-8 rounded-xl border border-slate-700 bg-slate-900 p-6">
            <div>
                <p className="text-sm font-medium text-blue-400">
                    Explainable AI
                </p>

                <h2 className="mt-1 text-2xl font-bold text-white">
                    Why did the model make this prediction?
                </h2>

                <p className="mt-3 text-sm leading-6 text-slate-400">
                    SHAP explains how each input feature contributed to
                    the model's prediction. Positive values push the
                    model towards internship success, while negative
                    values push it towards internship not secured.
                </p>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-lg border border-green-500/20 bg-green-500/5 p-4">
                    <p className="text-sm font-medium text-green-400">
                        Positive contributions
                    </p>

                    <p className="mt-2 text-sm text-slate-300">
                        Push the model towards success.
                    </p>
                </div>

                <div className="rounded-lg border border-red-500/20 bg-red-500/5 p-4">
                    <p className="text-sm font-medium text-red-400">
                        Negative contributions
                    </p>

                    <p className="mt-2 text-sm text-slate-300">
                        Push the model towards not secured.
                    </p>
                </div>
            </div>

            <ContributionGroup
                title="Top positive contributions"
                items={positiveItems}
                positive={true}
            />

            <ContributionGroup
                title="Top negative contributions"
                items={negativeItems}
                positive={false}
            />

            <details className="group rounded-lg border border-slate-700 bg-slate-950/50">
                <summary className="cursor-pointer list-none p-4">
                    <div className="flex items-center justify-between gap-3">
                        <div>
                            <h3 className="font-semibold text-white">
                                Complete feature breakdown
                            </h3>

                            <p className="mt-1 text-sm text-slate-400">
                                {allItems.length} original model features,
                                ranked by absolute SHAP contribution.
                            </p>
                        </div>

                        <span className="text-slate-400 transition-transform group-open:rotate-180">
                            ▼
                        </span>
                    </div>
                </summary>

                <div className="space-y-3 border-t border-slate-800 p-4">
                    {allItems.length > 0 ? (
                        allItems.map((item, index) => (
                            <ContributionItem
                                key={`${item.feature}-${index}`}
                                item={item}
                                maxMagnitude={maxMagnitude}
                            />
                        ))
                    ) : (
                        <p className="text-sm text-slate-400">
                            Complete feature contributions are unavailable.
                        </p>
                    )}
                </div>
            </details>

            <div className="rounded-lg border border-amber-500/20 bg-amber-500/5 p-4">
                <h3 className="font-semibold text-amber-300">
                    Important interpretation note
                </h3>

                <p className="mt-2 text-sm leading-6 text-amber-200/80">
                    SHAP contributions are measured in log-odds, not
                    percentages. They explain the behaviour of this
                    trained model and do not establish causal effects.
                    Because the model was trained on synthetic data,
                    these explanations are experimental and require
                    real-world validation.
                </p>

                <p className="mt-3 text-xs text-amber-200/70">
                    Explanation method: {explanation.method || "SHAP"}
                    {" · "}
                    Output space: {explanation.output_space || "log_odds"}
                </p>
            </div>
        </section>
    );
}

export default PredictionExplanation;
