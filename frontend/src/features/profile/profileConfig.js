
export const profileSections = [
    {
        title: "Academic Information",
        description: "Your educational background and academic performance.",
        fields: [
            {
                key: "primary_target_roles",
                apiKey: "Primary Target Roles",
                label: "Primary Target Roles",
                type: "select",
                options: [
                    "Software Development (SDE)",
                    "Core Engineering / Electronics",
                    "Analyst / Consulting",
                    "Data Science / AI-ML",
                    "Full-Stack / Web / App Dev",
                    "Cloud / DevOps / CyberSecurity",
                ],
                placeholder: "e.g. Software Developer, Data Analyst",
            },
            {
                key: "cgpa",
                apiKey: "CGPA",
                label: "CGPA",
                type: "number",
                min: 5,
                max: 10,
                step: 0.01,
            },
            {
                key: "tenth_percentage",
                apiKey: "10th Percentage",
                label: "10th Percentage",
                type: "number",
                min: 40,
                max: 100,
                step: 0.01,
            },
            {
                key: "twelfth_percentage",
                apiKey: "12th Percentage",
                label: "12th Percentage",
                type: "number",
                min: 34.79,
                max: 100,
                step: 0.01,
            },
        ],
    },
    {
        title: "Technical Skills",
        description: "Your technical knowledge, projects and development activity.",
        fields: [
            {
                key: "core_cs_fundamentals",
                apiKey: "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
                label: "Core CS Fundamentals",
                type: "number",
                min: 2,
                max: 5,
                step: 1,
                help: "Rate your knowledge from 2 to 5.",
            },
            {
                key: "contest_rating",
                apiKey: "Highest Contest Rating / Competitive Programming Level",
                label: "Contest Rating / Competitive Programming Level",
                type: "select",
                options: [
                    "Beginner / Below 1400",
                    "Intermediate / 1400-1600",
                    "Advanced / 1600+",
                    "Never participated",
                ],
            },
            {
                key: "github_activity",
                apiKey: "GitHub Activity & Version Control Usage",
                label: "GitHub Activity",
                type: "select",
                options: [
                    "1 = No GitHub / Empty",
                    "2 = Uploaded college assignments only",
                    "3 = 2-4 clean project repositories",
                    "4 = Regular commits + deployed apps / open-source contributions",
                ],
            },
            {
                key: "completed_projects",
                apiKey: "Number of Completed Technical Projects on Resume",
                label: "Completed Technical Projects",
                type: "select",
                options: ["0", "1", "2", "3", "4+"],
            },
            {
                key: "project_complexity",
                apiKey: "Highest Complexity Level of Your Best Project",
                label: "Project Complexity",
                type: "select",
                options: [
                    "No completed project",
                    "Level 1: Basic CRUD / Static Website / Toy Dataset Notebook",
                    "Level 2: Cloned guided tutorial project",
                    "Level 3: Full-stack app or ML pipeline solving a custom problem (local execution)",
                    "Level 4: Cloud-deployed production app / Real users / Published research paper or patent",
                ],
            },
            {
                key: "certifications",
                apiKey: "Number of Relevant Technical Certifications Completed",
                label: "Relevant Certifications",
                type: "select",
                options: ["0", "1", "2", "3+"],
            },
        ],
    },
    {
        title: "Practical Experience",
        description: "Your participation, experience and interview preparation.",
        fields: [
            {
                key: "active_backlogs",
                apiKey: "Active Backlogs",
                label: "Active Backlogs",
                type: "select",
                options: ["0", "1", "2", "3 or more"],
            },
            {
                key: "hackathons_participated",
                apiKey: "Number of Hackathons or Coding Competitions Participated In",
                label: "Hackathons / Coding Competitions Participated",
                type: "select",
                options: ["0", "1-2", "3-5", "6+"],
            },
            {
                key: "hackathon_wins",
                apiKey: "Hackathon / Technical Competition Wins or Finalist Finishes",
                label: "Hackathon Wins / Finalist Finishes",
                type: "select",
                options: ["0", "1", "2 or more"],
            },
            {
                key: "prior_internship",
                apiKey: "Prior Mini-Internship / Industrial Training / Research Internship",
                label: "Prior Internship / Industrial Training",
                type: "select",
                options: [
                    "Unpaid / Training-based internship",
                    "Paid technical internship",
                    "None",
                ],
            },
            {
                key: "mock_interviews",
                apiKey: "Number of Mock Interviews Taken",
                label: "Mock Interviews Taken",
                type: "select",
                options: ["0", "1-2", "3-5", "6+"],
            },
            {
                key: "position_of_responsibility",
                apiKey: "Position of Responsibility",
                label: "Position of Responsibility",
                type: "select",
                options: [
                    "Core Coordinator / Team Lead",
                    "Member only",
                    "No",
                ],
            },
        ],
    },
    {
        title: "Communication & Aptitude",
        description: "Your communication confidence and aptitude preparation.",
        fields: [
            {
                key: "english_communication",
                apiKey: "English Communication & Technical Explanation Confidence",
                label: "English Communication Confidence",
                type: "number",
                min: 1,
                max: 5,
                step: 1,
            },
            {
                key: "aptitude_preparedness",
                apiKey: "Quantitative Aptitude & Logical Reasoning Preparedness",
                label: "Quantitative Aptitude & Logical Reasoning",
                type: "number",
                min: 1,
                max: 5,
                step: 1,
            },
        ],
    },
];

// Map database response fields to the form's internal field names.
export const responseFieldMap = {
    primary_target_roles: "primary_target_roles",
    cgpa: "cgpa",
    tenth_percentage: "tenth_percentage",
    twelfth_percentage: "twelfth_percentage",
    active_backlogs: "active_backlogs",
    core_cs_fundamentals: "core_cs_fundamentals_knowledge",
    contest_rating: "highest_contest_rating",
    hackathons_participated: "number_of_hackathons",
    hackathon_wins: "hackathon_wins",
    github_activity: "github_activity",
    completed_projects: "completed_projects",
    project_complexity: "project_complexity",
    certifications: "certifications",
    prior_internship: "prior_internship",
    mock_interviews: "mock_interviews",
    english_communication: "english_communication",
    aptitude_preparedness: "aptitude_preparedness",
    position_of_responsibility: "position_of_responsibility",
};

export const emptyProfile = Object.fromEntries(
    Object.keys(responseFieldMap).map((key) => [key, ""])
);

export function profileToForm(profile) {
    return Object.fromEntries(
        Object.entries(responseFieldMap).map(([formKey, responseKey]) => [
            formKey,
            profile[responseKey] ?? "",
        ])
    );
}

export function formToApiPayload(form) {
    const payload = {};

    for (const section of profileSections) {
        for (const field of section.fields) {
            const value = form[field.key];

            if (field.type === "number") {
                payload[field.apiKey] = Number(value);
            } else if (
                field.type === "select" &&
                field.valueType === "number"
            ) {
                payload[field.apiKey] = Number(value);
            } else {
                payload[field.apiKey] = value.trim();
            }
        }
    }

    return payload;
}


// export const profileSections = [
//     {
//         title: "Academic Information",
//         description: "Your educational background and academic performance.",
//         fields: [
//             {
//                 key: "graduation_year",
//                 apiKey: "Graduation Year",
//                 label: "Graduation Year",
//                 type: "number",
//                 min: 2021,
//                 max: 2027,
//                 step: 1,
//             },
//             {
//                 key: "department",
//                 apiKey: "Department",
//                 label: "Department",
//                 type: "select",
//                 options: [
//                     "ME", "ECE", "Civil", "CSE", "IT", "EE", "CSE-AIML/DS",
//                 ],
//                 placeholder: "e.g. Information Technology",
//             },
//             {
//                 key: "primary_target_roles",
//                 apiKey: "Primary Target Roles",
//                 label: "Primary Target Roles",
//                 type: "select",
//                 options: [
//                     "Software Development (SDE)",
//                     "Core Engineering / Electronics",
//                     "Analyst / Consulting",
//                     "Data Science / AI-ML",
//                     "Full-Stack / Web / App Dev",
//                     "Cloud / DevOps / CyberSecurity",
//                 ],
//                 placeholder: "e.g. Software Developer, Data Analyst",
//             },
//             {
//                 key: "cgpa",
//                 apiKey: "CGPA",
//                 label: "CGPA",
//                 type: "number",
//                 min: 5,
//                 max: 10,
//                 step: 0.01,
//             },
//             {
//                 key: "tenth_percentage",
//                 apiKey: "10th Percentage",
//                 label: "10th Percentage",
//                 type: "number",
//                 min: 40,
//                 max: 100,
//                 step: 0.01,
//             },
//             {
//                 key: "twelfth_percentage",
//                 apiKey: "12th Percentage",
//                 label: "12th Percentage",
//                 type: "number",
//                 min: 34.79,
//                 max: 100,
//                 step: 0.01,
//             },
//             {
//                 key: "has_diploma",
//                 apiKey: "Has Diploma",
//                 label: "Have you completed a diploma?",
//                 valueType: "number",
//                 type: "select",
//                 options: [
//                     { label: "No", value: 0 },
//                     { label: "Yes", value: 1 },
//                 ],
//             },
//             {
//                 key: "diploma_percentage",
//                 apiKey: "Diploma Percentage",
//                 label: "Diploma Percentage",
//                 type: "number",
//                 min: 0,
//                 max: 100,
//                 step: 0.01,
//             },
//         ],
//     },
//     {
//         title: "Technical Skills",
//         description: "Your technical knowledge, projects and development activity.",
//         fields: [
//             {
//                 key: "core_cs_fundamentals",
//                 apiKey: "Core CS Fundamentals Knowledge (DBMS, OS, CN, OOPs)",
//                 label: "Core CS Fundamentals",
//                 type: "number",
//                 min: 2,
//                 max: 5,
//                 step: 1,
//                 help: "Rate your knowledge from 2 to 5.",
//             },
//             {
//                 key: "contest_rating",
//                 apiKey: "Highest Contest Rating / Competitive Programming Level",
//                 label: "Contest Rating / Competitive Programming Level",
//                 type: "select",
//                 options: [
//                     "Beginner / Below 1400",
//                     "Intermediate / 1400-1600",
//                     "Advanced / 1600+",
//                     "Never participated",
//                 ],
//             },
//             {
//                 key: "github_activity",
//                 apiKey: "GitHub Activity & Version Control Usage",
//                 label: "GitHub Activity",
//                 type: "select",
//                 options: [
//                     "1 = No GitHub / Empty",
//                     "2 = Uploaded college assignments only",
//                     "3 = 2-4 clean project repositories",
//                     "4 = Regular commits + deployed apps / open-source contributions",
//                 ],
//             },
//             {
//                 key: "completed_projects",
//                 apiKey: "Number of Completed Technical Projects on Resume",
//                 label: "Completed Technical Projects",
//                 type: "select",
//                 options: ["0", "1", "2", "3", "4+"],
//             },
//             {
//                 key: "project_complexity",
//                 apiKey: "Highest Complexity Level of Your Best Project",
//                 label: "Project Complexity",
//                 type: "select",
//                 options: [
//                     "No completed project",
//                     "Level 1: Basic CRUD / Static Website / Toy Dataset Notebook",
//                     "Level 2: Cloned guided tutorial project",
//                     "Level 3: Full-stack app or ML pipeline solving a custom problem (local execution)",
//                     "Level 4: Cloud-deployed production app / Real users / Published research paper or patent",
//                 ],
//             },
//             {
//                 key: "certifications",
//                 apiKey: "Number of Relevant Technical Certifications Completed",
//                 label: "Relevant Certifications",
//                 type: "select",
//                 options: ["0", "1", "2", "3+"],
//             },
//         ],
//     },
//     {
//         title: "Practical Experience",
//         description: "Your participation, experience and interview preparation.",
//         fields: [
//             {
//                 key: "active_backlogs",
//                 apiKey: "Active Backlogs",
//                 label: "Active Backlogs",
//                 type: "select",
//                 options: ["0", "1", "2", "3 or more"],
//             },
//             {
//                 key: "hackathons_participated",
//                 apiKey: "Number of Hackathons or Coding Competitions Participated In",
//                 label: "Hackathons / Coding Competitions Participated",
//                 type: "select",
//                 options: ["0", "1-2", "3-5", "6+"],
//             },
//             {
//                 key: "hackathon_wins",
//                 apiKey: "Hackathon / Technical Competition Wins or Finalist Finishes",
//                 label: "Hackathon Wins / Finalist Finishes",
//                 type: "select",
//                 options: ["0", "1", "2 or more"],
//             },
//             {
//                 key: "prior_internship",
//                 apiKey: "Prior Mini-Internship / Industrial Training / Research Internship",
//                 label: "Prior Internship / Industrial Training",
//                 type: "select",
//                 options: [
//                     "Unpaid / Training-based internship",
//                     "Paid technical internship",
//                     "None",
//                 ],
//             },
//             {
//                 key: "mock_interviews",
//                 apiKey: "Number of Mock Interviews Taken",
//                 label: "Mock Interviews Taken",
//                 type: "select",
//                 options: ["0", "1-2", "3-5", "6+"],
//             },
//             {
//                 key: "position_of_responsibility",
//                 apiKey: "Position of Responsibility",
//                 label: "Position of Responsibility",
//                 type: "select",
//                 options: [
//                     "Core Coordinator / Team Lead",
//                     "Member only",
//                     "No",
//                 ],
//             },
//         ],
//     },
//     {
//         title: "Communication & Aptitude",
//         description: "Your communication confidence and aptitude preparation.",
//         fields: [
//             {
//                 key: "english_communication",
//                 apiKey: "English Communication & Technical Explanation Confidence",
//                 label: "English Communication Confidence",
//                 type: "number",
//                 min: 1,
//                 max: 5,
//                 step: 1,
//             },
//             {
//                 key: "aptitude_preparedness",
//                 apiKey: "Quantitative Aptitude & Logical Reasoning Preparedness",
//                 label: "Quantitative Aptitude & Logical Reasoning",
//                 type: "number",
//                 min: 1,
//                 max: 5,
//                 step: 1,
//             },
//         ],
//     },
// ];

// // Map database response fields to the form's internal field names.
// export const responseFieldMap = {
//     graduation_year: "graduation_year",
//     department: "department",
//     primary_target_roles: "primary_target_roles",
//     cgpa: "cgpa",
//     tenth_percentage: "tenth_percentage",
//     twelfth_percentage: "twelfth_percentage",
//     diploma_percentage: "diploma_percentage",
//     has_diploma: "has_diploma",
//     active_backlogs: "active_backlogs",
//     core_cs_fundamentals: "core_cs_fundamentals_knowledge",
//     contest_rating: "highest_contest_rating",
//     hackathons_participated: "number_of_hackathons",
//     hackathon_wins: "hackathon_wins",
//     github_activity: "github_activity",
//     completed_projects: "completed_projects",
//     project_complexity: "project_complexity",
//     certifications: "certifications",
//     prior_internship: "prior_internship",
//     mock_interviews: "mock_interviews",
//     english_communication: "english_communication",
//     aptitude_preparedness: "aptitude_preparedness",
//     position_of_responsibility: "position_of_responsibility",
// };

// export const emptyProfile = Object.fromEntries(
//     Object.keys(responseFieldMap).map((key) => [key, ""])
// );

// export function profileToForm(profile) {
//     return Object.fromEntries(
//         Object.entries(responseFieldMap).map(([formKey, responseKey]) => [
//             formKey,
//             profile[responseKey] ?? "",
//         ])
//     );
// }


// export function formToApiPayload(form) {
//     const payload = {};

//     for (const section of profileSections) {
//         for (const field of section.fields) {
//             const value = form[field.key];

//             if (field.type === "number") {
//                 payload[field.apiKey] = Number(value);
//             } else if (
//                 field.type === "select" &&
//                 field.valueType === "number"
//             ) {
//                 payload[field.apiKey] = Number(value);
//             } else {
//                 payload[field.apiKey] = value.trim();
//             }
//         }
//     }

//     return payload;
// }
