<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';

    let payments = $state([]);
    let loading = $state(true);
    let totalRevenue = $derived(payments.reduce((acc, p) => acc + (p.payment_type === 'signature' ? p.amount : 0), 0));

    onMount(async () => {
        try {
            const allPayments = await apiFetch('/admin/payments');
            payments = allPayments.filter(p => p.payment_type === 'signature');
        } catch (err) {
            console.error('Failed to fetch revenue data:', err);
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
            day: 'numeric'
        });
    }
</script>

<div class="space-y-8">
    <div class="flex justify-between items-center">
        <div>
            <h1 class="font-headline text-3xl font-bold text-slate-900 text-transparent bg-clip-text bg-gradient-to-r from-blue-600 to-blue-400">Revenue Analytics</h1>
            <p class="text-slate-500 mt-1">Platform earnings from loan signature fees (KES 1.00 per loan)</p>
        </div>
    </div>

    <!-- Revenue Hero Card -->
    <div class="bg-gradient-to-br from-[#0058be] to-[#2170e4] rounded-3xl p-10 text-white shadow-2xl shadow-blue-500/20 relative overflow-hidden">
        <div class="relative z-10">
            <p class="text-blue-100 font-bold uppercase tracking-[0.2em] text-xs">Total Platform Revenue</p>
            <h2 class="text-5xl font-black mt-4">{loading ? '...' : formatCurrency(totalRevenue)}</h2>
            <div class="flex gap-4 mt-8">
                <div class="bg-white/10 backdrop-blur-md rounded-2xl px-6 py-4 border border-white/10">
                    <p class="text-blue-100 text-[10px] font-bold uppercase tracking-widest">Total Signatures</p>
                    <p class="text-2xl font-black">{payments.length}</p>
                </div>
                <div class="bg-white/10 backdrop-blur-md rounded-2xl px-6 py-4 border border-white/10">
                    <p class="text-blue-100 text-[10px] font-bold uppercase tracking-widest">Fee Per Loan</p>
                    <p class="text-2xl font-black">KES 1.00</p>
                </div>
            </div>
        </div>
        <!-- Decorative blobs -->
        <div class="absolute top-[-20%] right-[-10%] w-64 h-64 bg-white/10 rounded-full blur-3xl"></div>
        <div class="absolute bottom-[-20%] left-[-10%] w-48 h-48 bg-blue-400/20 rounded-full blur-2xl"></div>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden">
        <div class="px-8 py-6 border-b border-slate-100 flex justify-between items-center">
            <h3 class="font-bold text-slate-900">Revenue Stream (Signatures)</h3>
            <span class="material-symbols-outlined text-slate-400">filter_list</span>
        </div>
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-slate-50 border-b border-slate-100">
                        <th class="px-8 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">M-Pesa Ref</th>
                        <th class="px-8 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Borrower</th>
                        <th class="px-8 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Fee Amount</th>
                        <th class="px-8 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Date</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    {#if loading}
                        <tr>
                            <td colspan="4" class="px-8 py-10 text-center text-slate-400">Loading revenue data...</td>
                        </tr>
                    {:else if payments.length === 0}
                        <tr>
                            <td colspan="4" class="px-8 py-10 text-center text-slate-400">No signature fees recorded yet.</td>
                        </tr>
                    {:else}
                        {#each payments as payment}
                            <tr class="hover:bg-slate-50/50 transition-colors">
                                <td class="px-8 py-4">
                                    <div class="flex items-center gap-3">
                                        <div class="w-8 h-8 bg-amber-50 text-amber-600 rounded-lg flex items-center justify-center">
                                            <span class="material-symbols-outlined text-sm fill-1">verified</span>
                                        </div>
                                        <span class="font-mono text-sm font-bold text-slate-900">{payment.mpesa_ref}</span>
                                    </div>
                                </td>
                                <td class="px-8 py-4 text-sm text-slate-600">{payment.payer_phone}</td>
                                <td class="px-8 py-4 font-bold text-slate-900">{formatCurrency(payment.amount)}</td>
                                <td class="px-8 py-4 text-sm text-slate-500">{formatDate(payment.created_at)}</td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
