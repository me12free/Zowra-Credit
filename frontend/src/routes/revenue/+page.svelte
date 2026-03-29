<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';
    import { toast } from '$lib/toast';
    import type { AdminPayment } from '$lib/types';
    import { getUserMessage } from '$lib/userMessage';

    let payments = $state<AdminPayment[]>([]);
    let loading = $state(true);
    let totalRevenue = $derived(payments.reduce((acc, p) => acc + (p.payment_type === 'signature' ? p.amount : 0), 0));

    onMount(async () => {
        try {
            const allPayments = (await apiFetch('/admin/payments')) as AdminPayment[];
            payments = allPayments.filter((p) => p.payment_type === 'signature');
            toast.success('Revenue data loaded.');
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
            day: 'numeric'
        });
    }
</script>

<div class="space-y-10">
    <div class="flex items-end justify-between">
        <div>
            <h2 class="mb-1 text-3xl font-extrabold font-headline tracking-tight text-brand-neutral">Revenue Analytics</h2>
            <p class="max-w-2xl text-sm font-body leading-relaxed text-brand-neutral/70">
                Platform earnings generated from loan signature fees and ecosystem service charges.
            </p>
        </div>
        <div class="flex gap-3">
            <button
                type="button"
                class="flex items-center rounded-xl border border-brand-border bg-white px-5 py-3 text-[11px] font-bold uppercase tracking-widest text-brand-neutral shadow-[0_1px_3px_rgba(32,146,106,0.04)] transition-colors hover:bg-brand-primary-10"
            >
                <span class="material-symbols-outlined mr-2 text-sm">calendar_month</span>
                This Month
            </button>
        </div>
    </div>

    <div class="premium-card rounded-3xl border-brand-primary/15 p-10 md:p-12">
        <div class="flex flex-col items-start justify-between gap-10 md:flex-row md:items-center">
            <div class="min-w-0 flex-1">
                <p class="mb-2 text-[10px] font-bold uppercase tracking-[0.2em] text-brand-neutral/55">Total Platform Revenue</p>
                <h2 class="font-headline text-4xl font-black tracking-tight text-brand-neutral md:text-5xl">
                    {loading ? 'KSh 0.00' : formatCurrency(totalRevenue)}
                </h2>
                <div class="mt-10 flex flex-wrap gap-6">
                    <div class="rounded-2xl border border-brand-primary-20 bg-white px-6 py-4">
                        <p class="mb-1 text-[9px] font-bold uppercase tracking-widest text-brand-neutral/55">Signature Count</p>
                        <p class="font-headline text-xl font-bold text-brand-neutral">{payments.length}</p>
                    </div>
                    <div class="rounded-2xl border border-brand-primary-20 bg-white px-6 py-4">
                        <p class="mb-1 text-[9px] font-bold uppercase tracking-widest text-brand-neutral/55">Avg. Fee Value</p>
                        <p class="font-headline text-xl font-bold text-brand-neutral">KSh 1.00</p>
                    </div>
                </div>
            </div>
            <div class="flex w-full flex-col justify-between rounded-2xl border border-brand-primary-20 bg-white p-6 md:w-64">
                <div class="flex items-center justify-between">
                    <span class="text-[10px] font-bold uppercase tracking-widest text-brand-neutral/55">Target Hit</span>
                    <span class="text-[10px] font-bold text-brand-primary">84%</span>
                </div>
                <div class="mt-4 h-1.5 w-full overflow-hidden rounded-full bg-brand-primary-10">
                    <div class="h-full w-[84%] rounded-full bg-brand-primary"></div>
                </div>
                <p class="mt-4 text-[10px] text-brand-neutral/55">KSh 10,000.00 monthly goal</p>
            </div>
        </div>
    </div>

    <div class="premium-card overflow-hidden rounded-2xl border-brand-border bg-white">
        <div class="flex items-center justify-between border-b border-brand-border bg-brand-primary-10/40 px-8 py-6">
            <h3 class="text-sm font-bold uppercase tracking-wider text-brand-neutral">Revenue Stream (Signatures)</h3>
            <button type="button" class="text-brand-neutral/45 transition-colors hover:text-brand-primary">
                <span class="material-symbols-outlined">more_horiz</span>
            </button>
        </div>
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="border-b border-brand-border bg-white">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">
                            M-Pesa Reference
                        </th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Payer Identity</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Service Fee</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-brand-neutral/50">Settlement Date</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-brand-border">
                    {#if loading}
                        <tr>
                            <td colspan="4" class="px-8 py-12 text-center">
                                <p class="animate-pulse text-xs font-bold uppercase tracking-widest text-brand-neutral/50">
                                    Calculating revenue...
                                </p>
                            </td>
                        </tr>
                    {:else if payments.length === 0}
                        <tr>
                            <td colspan="4" class="px-8 py-12 text-center">
                                <p class="text-xs font-bold uppercase tracking-widest text-brand-neutral/50">No revenue recorded yet.</p>
                            </td>
                        </tr>
                    {:else}
                        {#each payments as payment}
                            <tr class="transition-colors hover:bg-brand-primary-10/50">
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-3">
                                        <div
                                            class="flex h-8 w-8 items-center justify-center rounded-lg border border-brand-primary-20 bg-brand-primary-10 text-brand-primary"
                                        >
                                            <span class="material-symbols-outlined fill-1 text-sm">verified</span>
                                        </div>
                                        <span class="font-mono text-sm font-bold text-brand-neutral">{payment.mpesa_ref}</span>
                                    </div>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-bold text-brand-neutral">{payment.payer_phone}</p>
                                    <p class="text-[10px] font-bold uppercase tracking-widest text-brand-neutral/50">Verified Farmer</p>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-black text-brand-neutral">{formatCurrency(payment.amount)}</p>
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

<style>
    .fill-1 {
        font-variation-settings: 'FILL' 1;
    }
</style>
