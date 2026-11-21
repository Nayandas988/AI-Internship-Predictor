
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL;

export class ApiError extends Error {
    constructor(message, status, data = null) {
        super(message);
        this.name = "ApiError";
        this.status = status;
        this.data = data;
    }
}

export async function apiRequest(
    endpoint,
    {
        method = "GET",
        body,
        token,
        headers = {},
        signal,
    } = {}
) {
    if (!API_BASE_URL) {
        throw new Error("VITE_API_BASE_URL is not configured.");
    }

    const requestHeaders = {
        Accept: "application/json",
        ...headers,
    };

    if (body !== undefined) {
        requestHeaders["Content-Type"] = "application/json";
    }

    if (token) {
        requestHeaders.Authorization = `Bearer ${token}`;
    }

    let response;

    try {
        response = await fetch(
            `${API_BASE_URL}${endpoint}`,
            {
                method,
                headers: requestHeaders,
                body: body === undefined
                    ? undefined
                    : JSON.stringify(body),
                signal,
            }
        );
    } catch (error) {
        if (error.name === "AbortError") {
            throw error;
        }

        throw new ApiError(
            "Unable to connect to the server.",
            0
        );
    }

    const contentType = response.headers.get("content-type");

    let data = null;

    // if (contentType?.includes("application/json")) {
    //     data = await response.json();
    // }

    if (contentType?.includes("application/json")) {
        try {
            data = await response.json();
        } catch {
            throw new ApiError(
                "The server returned an invalid response.",
                response.status
            );
        }
    }

    if (!response.ok) {
        const detail = data?.detail;

        const message =
            typeof detail === "string"
                ? detail
                : `Request failed (${response.status}).`;

        throw new ApiError(
            message,
            response.status,
            data
        );
    }

    return data;
}
