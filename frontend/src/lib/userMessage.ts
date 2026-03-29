/** Map any thrown value to a safe, short message for UI (no stack traces or SQL). */

export const GENERIC_USER_MESSAGE = 'Something went wrong. Please try again.';
export const NETWORK_USER_MESSAGE =
    "We couldn't reach the server. Check that the API is running and your connection.";

const GENERIC = GENERIC_USER_MESSAGE;
const NETWORK = NETWORK_USER_MESSAGE;

const LEAK_PATTERN =
    /traceback|sqlalchemy|psycopg|undefinedcolumn|syntaxerror|internal server|exception:|file ["']\/|\/usr\/|\/app\/|column\s+[\w.]+\s+does not exist/i;

export function getUserMessage(err: unknown): string {
    if (err === null || err === undefined) return GENERIC;

    if (typeof err === 'object') {
        const name = 'name' in err && typeof (err as { name?: string }).name === 'string' ? (err as Error).name : '';
        if (name === 'AbortError') return 'Request was cancelled.';

        if ('message' in err && typeof (err as Error).message === 'string') {
            return sanitizeRawMessage((err as Error).message);
        }
    }

    if (typeof err === 'string') return sanitizeRawMessage(err);

    return GENERIC;
}

export function sanitizeRawMessage(raw: string): string {
    const msg = raw.trim();
    if (!msg) return GENERIC;

    if (isNetworkErrorMessage(msg)) return NETWORK;
    if (msg.length > 400 || LEAK_PATTERN.test(msg)) return GENERIC;

    return msg.length > 200 ? `${msg.slice(0, 197)}…` : msg;
}

function isNetworkErrorMessage(msg: string): boolean {
    const m = msg.toLowerCase();
    return (
        m.includes('failed to fetch') ||
        m.includes('networkerror') ||
        m.includes('load failed') ||
        m.includes('network request failed') ||
        m === 'the user aborted a request.' ||
        m.includes('fetch failed')
    );
}

/** When we already know HTTP status and optional API detail (after sanitizing server errors). */
export function messageForHttpStatus(status: number, detail?: string): string {
    if (status >= 500) return GENERIC_USER_MESSAGE;
    const d = detail?.trim();
    const unusable = !d || d === GENERIC_USER_MESSAGE || LEAK_PATTERN.test(d);

    if (status === 401) return unusable ? 'Please sign in again.' : sanitizeRawMessage(d);
    if (status === 403) return unusable ? "You don't have permission to do that." : sanitizeRawMessage(d);
    if (status === 404) return unusable ? 'That information could not be found.' : sanitizeRawMessage(d);
    if (status === 422) return unusable ? 'Please check your input and try again.' : sanitizeRawMessage(d);

    if (!unusable) return sanitizeRawMessage(d);
    return GENERIC_USER_MESSAGE;
}
