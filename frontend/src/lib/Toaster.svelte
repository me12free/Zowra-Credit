<script lang="ts">
    import { toastStore } from '$lib/toast';
    import { fly } from 'svelte/transition';

    function icon(kind: import('$lib/toast').ToastKind) {
        switch (kind) {
            case 'success':
                return 'check_circle';
            case 'error':
                return 'error';
            default:
                return 'info';
        }
    }

    function barColor(kind: import('$lib/toast').ToastKind) {
        switch (kind) {
            case 'success':
                return 'bg-emerald-500';
            case 'error':
                return 'bg-red-500';
            default:
                return 'bg-[#0058be]';
        }
    }
</script>

<div
    class="fixed top-4 right-4 z-[300] flex w-full max-w-md flex-col gap-2 pointer-events-none px-4 sm:px-0"
    aria-live="polite"
    aria-relevant="additions"
>
    {#each $toastStore as t (t.id)}
        <div
            class="pointer-events-auto flex overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-lg shadow-slate-900/10"
            in:fly={{ y: -12, duration: 220 }}
            out:fly={{ y: -8, duration: 180 }}
            role="status"
        >
            <div class="w-1 shrink-0 {barColor(t.kind)}"></div>
            <div class="flex min-w-0 flex-1 items-start gap-3 py-3 pl-3 pr-4">
                <span
                    class="material-symbols-outlined mt-0.5 shrink-0 text-xl {t.kind === 'success'
                        ? 'text-emerald-600'
                        : t.kind === 'error'
                          ? 'text-red-600'
                          : 'text-[#0058be]'}"
                    aria-hidden="true"
                >
                    {icon(t.kind)}
                </span>
                <p class="text-sm font-medium leading-snug text-slate-800">{t.message}</p>
            </div>
        </div>
    {/each}
</div>
