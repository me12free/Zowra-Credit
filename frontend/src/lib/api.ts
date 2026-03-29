export const BASE_URL = 'http://localhost:8000';

export async function apiFetch(endpoint: string, options: RequestInit = {}) {
    const token = typeof localStorage !== 'undefined' ? localStorage.getItem('token') : null;
    const clientToken = import.meta.env.VITE_CLIENT_API_TOKEN;
    const adminToken = import.meta.env.VITE_ADMIN_API_TOKEN;
    const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        ...(options.headers as Record<string, string>),
    };

    if (token) {
        headers['Authorization'] = `Bearer ${token}`;
        // For compatibility with some existing backend routes that use X-Admin-Token
        headers['X-Admin-Token'] = token; 
    }

    // Add client token for protected routes
    if (endpoint.startsWith('/api/v1/') || endpoint === '/mpesa/stk-push' || endpoint === '/mpesa/simulate') {
        if (clientToken) {
            headers['X-Client-Token'] = clientToken;
        }
    }

    // Add admin token for admin routes
    if (endpoint.startsWith('/admin/')) {
        if (adminToken) {
            headers['X-Admin-Token'] = adminToken;
        }
    }

    const response = await fetch(`${BASE_URL}${endpoint}`, {
        ...options,
        headers,
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
        throw new Error(error.detail || 'An error occurred');
    }

    return response.json();
}
