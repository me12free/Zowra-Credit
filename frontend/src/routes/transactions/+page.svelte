<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';
    import { toast } from '$lib/toast';
    import type { AdminPayment } from '$lib/types';
    import { getUserMessage } from '$lib/userMessage';

    let payments = $state<AdminPayment[]>([]);
    let loading = $state(true);

    onMount(async () => {
        try {
            payments = await apiFetch('/admin/payments');
            toast.success('Transactions loaded.');
        } catch (err) {
            toast.error(getUserMessage(err));
        } finally {
            loading = false;
        }
    });

    function formatCurrency(amount: number) {
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KSh' }).format(amount);
    }

    function formatDate(dateStr: string) {
        return new Date(dateStr).toLocaleDateString('en-KE', {
            year: 'numeric',
            month: 'short',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        });
    }

    function categoryClass(paymentType: string) {
        return paymentType === 'signature'
            ? 'border-brand-primary bg-white text-brand-primary'
            : 'border-brand-primary-20 bg-brand-primary-10 text-brand-neutral';
    }
</script>

<div class="space-y-10">
    <div class="flex items-end justify-between">
        <div>
            <h2 class="mb-1 text-3xl font-extrabold font-headline tracking-tight text-brand-neutral">Transaction Ledger</h2>
            <p class="max-w-2xl text-sm font-body leading-relaxed text-brand-neutral/70">
                Comprehensive audit log of all M-Pesa interactions, loan signatures, and repayments.
            </p>
        </div>
        <button
            type="button"
            class="flex items-center rounded-xl border border-brand-primary bg-transparent px-6 py-3 text-[11px] font-bold uppercase tracking-widest text-brand-primary transition-colors hover:bg-brand-primary-10"
        >
            <span class="material-symbols-outlined mr-2 text-sm">download</span>
            Export CSV
        </button>
    </div>

    <div class="premium-card overflow-hidden rounded-2xl border-brand-border bg-white">
        <div class="flex items-center justify-between border-b border-brand-border bg-brand-primary-10/40 p-6">
            <div class="flex items-center gap-4">
                <div class="relative">
                    <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-lg text-brand-neutral/40"
                        >search</span
                    >
                    <input
                        type="text"
                        placeholder="Search M-Pesa Ref..."
                        class="w-64 rounded-xl border border-brand-primary-20 bg-white py-2 pl-10 pr-4 text-sm text-brand-neutral transition-all focus:border-brand-primary-20 focus:outline-none focus:ring-2 focus:ring-brand-primary/30"
                    />
                </div>
            </div>
            <div class="flex items-center gap-3">
                <span class="text-[10px] font-bold uppercase tracking-widest text-brand-neutral/50">Auto-refresh:</span>
                <div class="relative h-4 w-8 rounded-full bg-brand-primary-20">
                    <div class="absolute right-0.5 top-0.5 h-3 w-3 rounded-full bg-brand-primary"></div>
                </div>
            </div>
        </div>

        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="border-b border-brand-border bg-white">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">
                            Transaction Ref
                        </th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Account</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Amount</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Category</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Timestamp</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-brand-border">
                    {#if loading}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <div class="flex flex-col items-center">
                                    <span class="material-symbols-outlined mb-2 animate-spin text-4xl text-brand-primary-40">sync</span>
                                    <p class="text-xs font-bold uppercase tracking-widest text-brand-neutral/50">Syncing Global Ledger...</p>
                                </div>
                            </td>
                        </tr>
                    {:else if payments.length === 0}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <p class="text-xs font-bold uppercase tracking-widest text-brand-neutral/50">No transactions found.</p>
                            </td>
                        </tr>
                    {:else}
                        {#each payments as payment}
                            <tr class="transition-colors hover:bg-brand-primary-10/50">
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-3">
                                        <div
                                            class="flex h-8 w-8 items-center justify-center rounded-lg border border-brand-primary-20 bg-white text-brand-neutral"
                                        >
                                            <span class="material-symbols-outlined text-sm">receipt_long</span>
                                        </div>
                                        <span class="font-mono text-sm font-bold text-brand-neutral">{payment.mpesa_ref}</span>
                                    </div>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-bold text-brand-neutral">{payment.payer_phone}</p>
                                    <p class="text-[10px] font-bold uppercase tracking-widest text-brand-neutral/50">M-Pesa Verified</p>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-black text-brand-neutral">{formatCurrency(payment.amount)}</p>
                                </td>
                                <td class="px-8 py-5">
                                    <span
                                        class="rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-wider {categoryClass(
                                            payment.payment_type
                                        )}"
                                    >
                                        {payment.payment_type}
                                    </span>
                                </td>
                                <td class="px-8 py-5 text-sm font-medium text-brand-neutral/70">
                                    {formatDate(payment.created_at)}
                                </td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
