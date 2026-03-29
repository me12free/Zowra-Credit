<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';

    let payments = $state([]);
    let loading = $state(true);

    onMount(async () => {
        try {
            payments = await apiFetch('/admin/payments');
        } catch (err) {
            console.error('Failed to fetch payments:', err);
        } finally {
            loading = false;
        }
    });

    function formatCurrency(amount: number) {
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KES' }).format(amount);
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
</script>

<div class="space-y-6">
    <div class="flex justify-between items-center">
        <div>
            <h1 class="font-headline text-3xl font-bold text-slate-900">Transactions</h1>
            <p class="text-slate-500 mt-1">Real-time log of all M-Pesa payments and signatures</p>
        </div>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-slate-50 border-b border-slate-100">
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Ref</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Payer</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Amount</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Type</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Date</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Loan ID</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    {#if loading}
                        <tr>
                            <td colspan="6" class="px-6 py-10 text-center text-slate-400">Loading transactions...</td>
                        </tr>
                    {:else if payments.length === 0}
                        <tr>
                            <td colspan="6" class="px-6 py-10 text-center text-slate-400">No transactions found.</td>
                        </tr>
                    {:else}
                        {#each payments as payment}
                            <tr class="hover:bg-slate-50/50 transition-colors">
                                <td class="px-6 py-4">
                                    <span class="font-mono text-sm font-bold text-slate-900">{payment.mpesa_ref}</span>
                                </td>
                                <td class="px-6 py-4 text-sm text-slate-600">{payment.payer_phone}</td>
                                <td class="px-6 py-4">
                                    <span class="font-bold text-slate-900">{formatCurrency(payment.amount)}</span>
                                </td>
                                <td class="px-6 py-4">
                                    <span class="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider
                                        {payment.payment_type === 'signature' ? 'bg-amber-100 text-amber-700' : 'bg-emerald-100 text-emerald-700'}">
                                        {payment.payment_type}
                                    </span>
                                </td>
                                <td class="px-6 py-4 text-sm text-slate-500">{formatDate(payment.created_at)}</td>
                                <td class="px-6 py-4 text-sm text-slate-400">#{payment.loan_id}</td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
