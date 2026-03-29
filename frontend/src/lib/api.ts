/** Backend origin — must match FastAPI `BASE_URL` and CORS `allow_origins`. */
import { messageForHttpStatus, NETWORK_USER_MESSAGE, sanitizeRawMessage } from '$lib/userMessage';

export const BASE_URL = (
    import.meta.env.VITE_PUBLIC_API_URL as string | undefined
)?.replace(/\/$/, '') || 'http://localhost:8000';

function extractDetail(payload: unknown): string {
    if (!payload || typeof payload !== 'object') return '';
    const d = (payload as { detail?: unknown }).detail;
    if (typeof d === 'string') return d;
    if (Array.isArray(d)) {
        return d
            .map((item) => {
                if (item && typeof item === 'object' && 'msg' in item) {
                    return String((item as { msg?: string }).msg ?? '');
                }
                return '';
            })
            .filter(Boolean)
            .join(' ');
    }
    return '';
}

async function readErrorPayload(response: Response): Promise<string> {
    const ct = response.headers.get('content-type') ?? '';
    if (ct.includes('application/json')) {
        const payload = await response.json().catch(() => null);
        return extractDetail(payload);
    }
    const text = await response.text().catch(() => '');
    const t = text.trim();
    if (!t || t.startsWith('<') || t.length > 800) return '';
    return t.slice(0, 300);
}

/**
 * Fetch JSON from the Zowra API.
 *
 * - `/admin/*` uses **static** `VITE_ADMIN_API_TOKEN` → `X-Admin-Token` (same value as backend `ADMIN_API_TOKEN`).
 * - `/api/v1/*`, STK simulate routes use `VITE_CLIENT_API_TOKEN` → `X-Client-Token` when backend `CLIENT_API_TOKEN` is set.
 * - User JWT (after login) is sent as `Authorization: Bearer` only for routes that expect it (e.g. `/auth/me`), **not** for admin.
 *
 * Throws `Error` with a **user-safe** message (no stack traces or raw server internals).
 */
export async function apiFetch(endpoint: string, options: RequestInit = {}) {
    const jwt = typeof localStorage !== 'undefined' ? localStorage.getItem('token') : null;
    const clientToken = import.meta.env.VITE_CLIENT_API_TOKEN as string | undefined;
    const adminToken = import.meta.env.VITE_ADMIN_API_TOKEN as string | undefined;

    const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        ...(options.headers as Record<string, string>),
    };

    const skipBearerForAuth =
        endpoint === '/auth/login' || endpoint === '/auth/signup';

    if (endpoint.startsWith('/admin/')) {
        if (adminToken) {
            headers['X-Admin-Token'] = adminToken;
        }
    } else if (jwt && !skipBearerForAuth) {
        headers['Authorization'] = `Bearer ${jwt}`;
    }

    if (
        endpoint.startsWith('/api/v1/') ||
        endpoint === '/mpesa/stk-push' ||
        endpoint === '/mpesa/simulate'
    ) {
        if (clientToken) {
            headers['X-Client-Token'] = clientToken;
        }
    }

    let response: Response;
    try {
        response = await fetch(`${BASE_URL}${endpoint}`, {
            ...options,
            headers,
        });
    } catch {
        throw new Error(NETWORK_USER_MESSAGE);
    }

    if (!response.ok) {
        const rawDetail = await readErrorPayload(response);
        const safeDetail = sanitizeRawMessage(rawDetail);
        throw new Error(messageForHttpStatus(response.status, safeDetail));
    }

    return response.json();
}
