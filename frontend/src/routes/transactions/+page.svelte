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
</script>

<div class="space-y-8">
    <div class="flex justify-between items-end">
        <div>
            <h2 class="text-3xl font-extrabold font-headline tracking-tight text-[#0f172a] mb-1">Transaction Ledger</h2>
            <p class="text-slate-500 font-body text-sm max-w-2xl leading-relaxed">Comprehensive audit log of all M-Pesa interactions, loan signatures, and repayments.</p>
        </div>
        <button class="bg-white border border-slate-200 text-slate-700 text-[11px] font-bold px-6 py-3 rounded-xl shadow-sm hover:bg-slate-50 transition-all flex items-center tracking-widest uppercase">
            <span class="material-symbols-outlined text-sm mr-2">download</span> 
            Export CSV
        </button>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden border border-slate-100 bg-white">
        <div class="p-6 border-b border-slate-50 flex items-center justify-between bg-slate-50/30">
            <div class="flex items-center gap-4">
                <div class="relative">
                    <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-lg">search</span>
                    <input type="text" placeholder="Search M-Pesa Ref..." class="pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm focus:ring-4 focus:ring-blue-500/5 focus:border-blue-500/20 w-64 transition-all">
                </div>
            </div>
            <div class="flex items-center gap-3">
                <span class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Auto-refresh:</span>
                <div class="w-8 h-4 bg-emerald-100 rounded-full relative">
                    <div class="w-3 h-3 bg-emerald-500 rounded-full absolute right-0.5 top-0.5"></div>
                </div>
            </div>
        </div>

        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-white border-b border-slate-50">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Transaction Ref</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Account</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Amount</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Category</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Timestamp</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-50">
                    {#if loading}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <div class="flex flex-col items-center">
                                    <span class="material-symbols-outlined text-4xl text-slate-200 animate-spin mb-2">sync</span>
                                    <p class="text-slate-400 text-xs font-bold uppercase tracking-widest">Syncing Global Ledger...</p>
                                </div>
                            </td>
                        </tr>
                    {:else if payments.length === 0}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <p class="text-slate-400 text-xs font-bold uppercase tracking-widest">No transactions found.</p>
                            </td>
                        </tr>
                    {:else}
                        {#each payments as payment}
                            <tr class="hover:bg-slate-50/50 transition-colors">
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-3">
                                        <div class="w-8 h-8 rounded-lg bg-slate-100 flex items-center justify-center text-[#0f172a]">
                                            <span class="material-symbols-outlined text-sm">receipt_long</span>
                                        </div>
                                        <span class="font-mono text-sm font-bold text-[#0f172a]">{payment.mpesa_ref}</span>
                                    </div>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-bold text-[#0f172a]">{payment.payer_phone}</p>
                                    <p class="text-[10px] text-slate-400 font-bold uppercase tracking-widest">M-Pesa Verified</p>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-black text-[#0f172a]">{formatCurrency(payment.amount)}</p>
                                </td>
                                <td class="px-8 py-5">
                                    <span class="px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider
                                        {payment.payment_type === 'signature' ? 'bg-amber-50 text-amber-600 border border-amber-100' : 'bg-emerald-50 text-emerald-600 border border-emerald-100'}">
                                        {payment.payment_type}
                                    </span>
                                </td>
                                <td class="px-8 py-5 text-sm text-slate-500 font-medium">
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
