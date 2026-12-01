
import { useState } from "react";

import {
    emptyProfile,
    formToApiPayload,
    profileSections,
} from "./profileConfig";

function ProfileForm({
    initialValues = emptyProfile,
    onSubmit,
    onPredict,
    onValuesChange,
    saving = false,
    predicting = false,
    showSaveButton = true,
}) {
    const [form, setForm] = useState(() => ({
        ...emptyProfile,
        ...initialValues,
    }));

    const [errors, setErrors] = useState({});

    function handleChange(key, value) {
        setForm((previous) => {
            const updatedForm = {
                ...previous,
                [key]: value,
            };

            onValuesChange?.(updatedForm);

            return updatedForm;
        });

        setErrors((previous) => ({
            ...previous,
            [key]: "",
        }));
    }

    function validate() {
        const nextErrors = {};

        for (const section of profileSections) {
            for (const field of section.fields) {
                const value = form[field.key];

                if (
                    value === "" ||
                    value === null ||
                    value === undefined
                ) {
                    nextErrors[field.key] = "This field is required.";
                    continue;
                }

                if (field.type === "number") {
                    const number = Number(value);

                    if (!Number.isFinite(number)) {
                        nextErrors[field.key] = "Enter a valid number.";
                    } else if (
                        number < field.min ||
                        number > field.max
                    ) {
                        nextErrors[field.key] =
                            `Value must be between ${field.min} and ${field.max}.`;
                    } else if (
                        field.step === 1 &&
                        !Number.isInteger(number)
                    ) {
                        nextErrors[field.key] = "Enter a whole number.";
                    }
                }

                if (
                    field.type === "text" &&
                    typeof value === "string" &&
                    !value.trim()
                ) {
                    nextErrors[field.key] = "This field cannot be blank.";
                }
            }
        }

        setErrors(nextErrors);

        return Object.keys(nextErrors).length === 0;
    }

    async function handleSubmit(event) {
        event.preventDefault();

        if (!showSaveButton || typeof onSubmit !== "function") return;
        if (saving || predicting) return;

        if (!validate()) return;

        await onSubmit(formToApiPayload(form));
    }

    async function handlePrediction() {
        if (saving || predicting) return;
        if (typeof onPredict !== "function") return;

        if (!validate()) return;

        await onPredict(formToApiPayload(form));
    }

    const busy = saving || predicting;

    return (
        <form onSubmit={handleSubmit} className="space-y-8">
            <fieldset
                disabled={busy}
                className="space-y-8 disabled:opacity-70"
            >
                {profileSections.map((section, sectionIndex) => (
                    <section
                        key={section.title}
                        className="rounded-2xl border border-slate-800 bg-slate-900 p-6"
                    >
                        <div className="mb-6">
                            <p className="text-sm font-medium text-blue-400">
                                Section {sectionIndex + 1} of {profileSections.length}
                            </p>

                            <h2 className="mt-1 text-xl font-semibold text-white">
                                {section.title}
                            </h2>

                            <p className="mt-1 text-sm text-slate-400">
                                {section.description}
                            </p>
                        </div>

                        <div className="grid gap-5 sm:grid-cols-2">
                            {section.fields.map((field) => (
                                <div key={field.key}>
                                    <label
                                        htmlFor={field.key}
                                        className="mb-2 block text-sm font-medium text-slate-300"
                                    >
                                        {field.label}
                                    </label>

                                    {field.type === "select" ? (
                                        <select
                                            id={field.key}
                                            value={form[field.key]}
                                            onChange={(event) =>
                                                handleChange(
                                                    field.key,
                                                    event.target.value
                                                )
                                            }
                                            required
                                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-blue-500 disabled:cursor-not-allowed"
                                        >
                                            <option value="">
                                                Select an option
                                            </option>

                                            {field.options.map((option) => {
                                                const optionValue =
                                                    typeof option === "string"
                                                        ? option
                                                        : option.value;

                                                const optionLabel =
                                                    typeof option === "string"
                                                        ? option
                                                        : option.label;

                                                return (
                                                    <option
                                                        key={optionValue}
                                                        value={optionValue}
                                                    >
                                                        {optionLabel}
                                                    </option>
                                                );
                                            })}
                                        </select>
                                    ) : (
                                        <input
                                            id={field.key}
                                            type={field.type}
                                            value={form[field.key]}
                                            onChange={(event) =>
                                                handleChange(
                                                    field.key,
                                                    event.target.value
                                                )
                                            }
                                            placeholder={field.placeholder || ""}
                                            min={field.min}
                                            max={field.max}
                                            step={field.step}
                                            required
                                            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none transition placeholder:text-slate-600 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 disabled:cursor-not-allowed"
                                        />
                                    )}

                                    {field.help && (
                                        <p className="mt-1 text-xs text-slate-500">
                                            {field.help}
                                        </p>
                                    )}

                                    {errors[field.key] && (
                                        <p
                                            className="mt-1 text-sm text-red-400"
                                            role="alert"
                                        >
                                            {errors[field.key]}
                                        </p>
                                    )}
                                </div>
                            ))}
                        </div>
                    </section>
                ))}
            </fieldset>

            <div className="flex flex-col gap-4 border-t border-slate-800 pt-6">
                <p className="text-sm text-slate-400">
                    All 18 profile fields are required.
                </p>

                <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
                    {showSaveButton && (
                        <button
                            type="submit"
                            disabled={busy}
                            className="rounded-lg border border-slate-700 px-6 py-3 font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
                        >
                            {saving
                                ? "Saving profile..."
                                : "Save Student Profile"}
                        </button>
                    )}

                    <button
                        type="button"
                        onClick={handlePrediction}
                        disabled={busy}
                        className="rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
                    >
                        {predicting
                            ? "Generating prediction..."
                            : "Generate Prediction"}
                    </button>
                </div>
            </div>
        </form>
    );
}

export default ProfileForm;


// import { useState } from "react";

// import {
//     emptyProfile,
//     formToApiPayload,
//     profileSections,
// } from "./profileConfig";

// function ProfileForm({
//     initialValues = emptyProfile,
//     onSubmit,
//     onPredict,
//     onValuesChange,
//     saving = false,
//     predicting = false,
//     showSaveButton = true,
// }) {
//     const [form, setForm] = useState(() => ({
//         ...emptyProfile,
//         ...initialValues,
//     }));

//     const [errors, setErrors] = useState({});

//     function handleChange(key, value) {
//         setForm((previous) => {
//             const updatedForm = {
//                 ...previous,
//                 [key]: value,
//             };

//             onValuesChange?.(updatedForm);

//             return updatedForm;
//         });

//         setErrors((previous) => ({
//             ...previous,
//             [key]: "",
//             diploma_percentage:
//                 key === "has_diploma"
//                     ? ""
//                     : previous.diploma_percentage,
//         }));
//     }

//     function validate() {
//         const nextErrors = {};

//         for (const section of profileSections) {
//             for (const field of section.fields) {
//                 const value = form[field.key];

//                 if (
//                     value === "" ||
//                     value === null ||
//                     value === undefined
//                 ) {
//                     nextErrors[field.key] = "This field is required.";
//                     continue;
//                 }

//                 if (field.type === "number") {
//                     const number = Number(value);

//                     if (!Number.isFinite(number)) {
//                         nextErrors[field.key] = "Enter a valid number.";
//                     } else if (
//                         number < field.min ||
//                         number > field.max
//                     ) {
//                         nextErrors[field.key] =
//                             `Value must be between ${field.min} and ${field.max}.`;
//                     } else if (
//                         field.step === 1 &&
//                         !Number.isInteger(number)
//                     ) {
//                         nextErrors[field.key] = "Enter a whole number.";
//                     }
//                 }

//                 if (
//                     field.type === "text" &&
//                     typeof value === "string" &&
//                     !value.trim()
//                 ) {
//                     nextErrors[field.key] = "This field cannot be blank.";
//                 }
//             }
//         }

//         const hasDiploma = Number(form.has_diploma);
//         const diplomaPercentage = Number(form.diploma_percentage);

//         if (
//             hasDiploma === 0 &&
//             diplomaPercentage !== 0
//         ) {
//             nextErrors.diploma_percentage =
//                 "Enter 0 when you have not completed a diploma.";
//         }

//         if (
//             hasDiploma === 1 &&
//             diplomaPercentage <= 0
//         ) {
//             nextErrors.diploma_percentage =
//                 "Enter a percentage greater than 0.";
//         }

//         setErrors(nextErrors);

//         return Object.keys(nextErrors).length === 0;
//     }

//     async function handleSubmit(event) {
//         event.preventDefault();

//         if (!showSaveButton || typeof onSubmit !== "function") return;
//         if (saving || predicting) return;

//         if (!validate()) return;

//         await onSubmit(formToApiPayload(form));
//     }

//     async function handlePrediction() {
//         if (saving || predicting) return;
//         if (typeof onPredict !== "function") return;

//         if (!validate()) return;

//         await onPredict(formToApiPayload(form));
//     }

//     const busy = saving || predicting;

//     return (
//         <form onSubmit={handleSubmit} className="space-y-8">
//             <fieldset
//                 disabled={busy}
//                 className="space-y-8 disabled:opacity-70"
//             >
//                 {profileSections.map((section, sectionIndex) => (
//                     <section
//                         key={section.title}
//                         className="rounded-2xl border border-slate-800 bg-slate-900 p-6"
//                     >
//                         <div className="mb-6">
//                             <p className="text-sm font-medium text-blue-400">
//                                 Section {sectionIndex + 1} of {profileSections.length}
//                             </p>

//                             <h2 className="mt-1 text-xl font-semibold text-white">
//                                 {section.title}
//                             </h2>

//                             <p className="mt-1 text-sm text-slate-400">
//                                 {section.description}
//                             </p>
//                         </div>

//                         <div className="grid gap-5 sm:grid-cols-2">
//                             {section.fields.map((field) => (
//                                 <div key={field.key}>
//                                     <label
//                                         htmlFor={field.key}
//                                         className="mb-2 block text-sm font-medium text-slate-300"
//                                     >
//                                         {field.label}
//                                     </label>

//                                     {field.type === "select" ? (
//                                         <select
//                                             id={field.key}
//                                             value={form[field.key]}
//                                             onChange={(event) =>
//                                                 handleChange(
//                                                     field.key,
//                                                     event.target.value
//                                                 )
//                                             }
//                                             required
//                                             className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none focus:border-blue-500 disabled:cursor-not-allowed"
//                                         >
//                                             <option value="">
//                                                 Select an option
//                                             </option>

//                                             {field.options.map((option) => {
//                                                 const optionValue =
//                                                     typeof option === "string"
//                                                         ? option
//                                                         : option.value;

//                                                 const optionLabel =
//                                                     typeof option === "string"
//                                                         ? option
//                                                         : option.label;

//                                                 return (
//                                                     <option
//                                                         key={optionValue}
//                                                         value={optionValue}
//                                                     >
//                                                         {optionLabel}
//                                                     </option>
//                                                 );
//                                             })}
//                                         </select>
//                                     ) : (
//                                         <input
//                                             id={field.key}
//                                             type={field.type}
//                                             value={form[field.key]}
//                                             onChange={(event) =>
//                                                 handleChange(
//                                                     field.key,
//                                                     event.target.value
//                                                 )
//                                             }
//                                             placeholder={field.placeholder || ""}
//                                             min={field.min}
//                                             max={field.max}
//                                             step={field.step}
//                                             required
//                                             className="w-full rounded-lg border border-slate-700 bg-slate-950 px-4 py-3 text-white outline-none transition placeholder:text-slate-600 focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 disabled:cursor-not-allowed"
//                                         />
//                                     )}

//                                     {field.help && (
//                                         <p className="mt-1 text-xs text-slate-500">
//                                             {field.help}
//                                         </p>
//                                     )}

//                                     {errors[field.key] && (
//                                         <p
//                                             className="mt-1 text-sm text-red-400"
//                                             role="alert"
//                                         >
//                                             {errors[field.key]}
//                                         </p>
//                                     )}
//                                 </div>
//                             ))}
//                         </div>
//                     </section>
//                 ))}
//             </fieldset>

//             <div className="flex flex-col gap-4 border-t border-slate-800 pt-6">
//                 <p className="text-sm text-slate-400">
//                     All 22 profile fields are required. Only 20 fields are
//                     used by the prediction model.
//                 </p>

//                 <div className="flex flex-col gap-3 sm:flex-row sm:justify-end">
//                     {showSaveButton && (
//                         <button
//                             type="submit"
//                             disabled={busy}
//                             className="rounded-lg border border-slate-700 px-6 py-3 font-semibold text-white transition hover:bg-slate-800 disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
//                         >
//                             {saving
//                                 ? "Saving profile..."
//                                 : "Save Student Profile"}
//                         </button>
//                     )}

//                     <button
//                         type="button"
//                         onClick={handlePrediction}
//                         disabled={busy}
//                         className="rounded-lg bg-blue-600 px-6 py-3 font-semibold text-white transition hover:bg-blue-500 disabled:cursor-not-allowed disabled:opacity-50 cursor-pointer"
//                     >
//                         {predicting
//                             ? "Generating prediction..."
//                             : "Generate Prediction"}
//                     </button>
//                 </div>
//             </div>
//         </form>
//     );
// }

// export default ProfileForm;
