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

<div class="space-y-8">
    <div class="flex justify-between items-end">
        <div>
            <h2 class="text-3xl font-extrabold font-headline tracking-tight text-[#0f172a] mb-1">Revenue Analytics</h2>
            <p class="text-slate-500 font-body text-sm max-w-2xl leading-relaxed">Platform earnings generated from loan signature fees and ecosystem service charges.</p>
        </div>
        <div class="flex gap-3">
            <button class="bg-white border border-slate-200 text-slate-700 text-[11px] font-bold px-5 py-3 rounded-xl shadow-sm hover:bg-slate-50 transition-all flex items-center tracking-widest uppercase">
                <span class="material-symbols-outlined text-sm mr-2">calendar_month</span> 
                This Month
            </button>
        </div>
    </div>

    <!-- Revenue Hero Card -->
    <div class="bg-[#070b14] rounded-3xl p-10 text-white shadow-2xl relative overflow-hidden">
        <div class="absolute top-0 right-0 w-96 h-96 bg-blue-600/10 rounded-full blur-3xl -mr-32 -mt-32"></div>
        <div class="absolute bottom-0 left-0 w-64 h-64 bg-emerald-600/5 rounded-full blur-3xl -ml-20 -mb-20"></div>
        
        <div class="relative z-10 flex flex-col md:flex-row justify-between items-start md:items-center gap-8">
            <div>
                <p class="text-blue-400 font-bold uppercase tracking-[0.2em] text-[10px] mb-2">Total Platform Revenue</p>
                <h2 class="text-5xl font-black font-headline tracking-tight">{loading ? 'KSh 0.00' : formatCurrency(totalRevenue)}</h2>
                <div class="flex gap-6 mt-8">
                    <div class="bg-white/5 border border-white/10 rounded-2xl px-6 py-4">
                        <p class="text-slate-400 text-[9px] font-bold uppercase tracking-widest mb-1">Signature Count</p>
                        <p class="text-xl font-bold font-headline">{payments.length}</p>
                    </div>
                    <div class="bg-white/5 border border-white/10 rounded-2xl px-6 py-4">
                        <p class="text-slate-400 text-[9px] font-bold uppercase tracking-widest mb-1">Avg. Fee Value</p>
                        <p class="text-xl font-bold font-headline">KSh 1.00</p>
                    </div>
                </div>
            </div>
            <div class="w-full md:w-64 h-32 bg-white/5 rounded-2xl border border-white/10 p-6 flex flex-col justify-between">
                <div class="flex justify-between items-center">
                    <span class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">Target Hit</span>
                    <span class="text-[10px] font-bold text-emerald-400">84%</span>
                </div>
                <div class="w-full h-1.5 bg-white/5 rounded-full overflow-hidden">
                    <div class="h-full bg-blue-500 w-[84%]"></div>
                </div>
                <p class="text-[10px] text-slate-500">KSh 10,000.00 monthly goal</p>
            </div>
        </div>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden border border-slate-100 bg-white">
        <div class="px-8 py-6 border-b border-slate-50 flex justify-between items-center bg-slate-50/30">
            <h3 class="font-bold text-[#0f172a] text-sm uppercase tracking-wider">Revenue Stream (Signatures)</h3>
            <button class="text-slate-400 hover:text-[#0058be] transition-colors">
                <span class="material-symbols-outlined">more_horiz</span>
            </button>
        </div>
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-white border-b border-slate-50">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">M-Pesa Reference</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Payer Identity</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Service Fee</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Settlement Date</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-50">
                    {#if loading}
                        <tr>
                            <td colspan="4" class="px-8 py-12 text-center">
                                <p class="text-slate-400 text-xs font-bold uppercase tracking-widest animate-pulse">Calculating revenue...</p>
                            </td>
                        </tr>
                    {:else if payments.length === 0}
                        <tr>
                            <td colspan="4" class="px-8 py-12 text-center">
                                <p class="text-slate-400 text-xs font-bold uppercase tracking-widest">No revenue recorded yet.</p>
                            </td>
                        </tr>
                    {:else}
                        {#each payments as payment}
                            <tr class="hover:bg-slate-50/50 transition-colors group">
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-3">
                                        <div class="w-8 h-8 bg-amber-50 text-amber-600 rounded-lg flex items-center justify-center group-hover:bg-amber-100 transition-colors">
                                            <span class="material-symbols-outlined text-sm fill-1">verified</span>
                                        </div>
                                        <span class="font-mono text-sm font-bold text-[#0f172a]">{payment.mpesa_ref}</span>
                                    </div>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-bold text-[#0f172a]">{payment.payer_phone}</p>
                                    <p class="text-[10px] text-slate-400 font-bold uppercase tracking-widest">Verified Farmer</p>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-black text-[#0f172a]">{formatCurrency(payment.amount)}</p>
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
