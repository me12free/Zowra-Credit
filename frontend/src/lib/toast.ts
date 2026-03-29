import { writable } from 'svelte/store';

export type ToastKind = 'success' | 'error' | 'info';

export type ToastItem = { id: number; message: string; kind: ToastKind };

const durationMs = 4800;
let nextId = 0;

const { subscribe, update } = writable<ToastItem[]>([]);

export const toastStore = { subscribe };

function dismiss(id: number) {
    update((list) => list.filter((t) => t.id !== id));
}

function push(message: string, kind: ToastKind) {
    const id = ++nextId;
    update((list) => [...list, { id, message, kind }]);
    setTimeout(() => dismiss(id), durationMs);
}

export const toast = Object.assign(
    (message: string, kind: ToastKind = 'info') => push(message, kind),
    {
        success: (message: string) => push(message, 'success'),
        error: (message: string) => push(message, 'error'),
        info: (message: string) => push(message, 'info'),
    }
);
