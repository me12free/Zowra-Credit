<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';

    let loans = $state([]);
    let loading = $state(true);

    onMount(async () => {
        try {
            loans = await apiFetch('/admin/loans');
        } catch (err) {
            console.error('Failed to fetch loans:', err);
        } finally {
            loading = false;
        }
    });

    function formatCurrency(amount: number) {
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KSh' }).format(amount);
    }

    function formatDate(dateStr: string | null) {
        if (!dateStr) return 'N/A';
        return new Date(dateStr).toLocaleDateString('en-KE', {
            year: 'numeric',
            month: 'short',
            day: 'numeric'
        });
    }

    function getStatusClass(status: string) {
        switch (status.toLowerCase()) {
            case 'repaid': return 'bg-brand-surface text-brand-success border-brand-success/20';
            case 'confirmed': return 'bg-brand-primary/5 text-brand-primary border-brand-primary/20';
            case 'pending': return 'bg-amber-50 text-amber-600 border-amber-100';
            default: return 'bg-brand-bg text-slate-600 border-brand-dark/10';
        }
    }
</script>

<div class="space-y-8">
    <div class="flex justify-between items-end">
        <div>
            <h2 class="text-3xl font-extrabold font-headline tracking-tight text-brand-dark mb-1">Loan Portfolio</h2>
            <p class="text-slate-500 font-body text-sm max-w-2xl leading-relaxed">Active credit tracking and repayment monitoring for all ecosystem disbursements.</p>
        </div>
        <button class="bg-gradient-to-br from-brand-primary to-brand-success text-white text-[11px] font-bold px-6 py-3 rounded-xl shadow-lg shadow-brand-primary/20 hover:shadow-xl transition-all flex items-center tracking-widest uppercase">
            <span class="material-symbols-outlined text-sm mr-2">add_card</span> 
            Issue New Loan
        </button>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden border-brand-dark/5 bg-white">
        <div class="p-6 border-b border-brand-bg flex items-center justify-between bg-brand-bg/30">
            <div class="flex items-center gap-4">
                <div class="relative">
                    <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-lg">search</span>
                    <input type="text" placeholder="Filter by borrower..." class="pl-10 pr-4 py-2 bg-white border border-brand-dark/10 rounded-xl text-sm focus:ring-4 focus:ring-brand-primary/5 focus:border-brand-primary/20 w-64 transition-all">
                </div>
            </div>
            <div class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                Real-time Sync Active
            </div>
        </div>

        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-white border-b border-brand-bg">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Loan Reference</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Borrower</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Principal</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Outstanding</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Status</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Maturity</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-brand-bg">
                    {#if loading}
                        <tr>
                            <td colspan="6" class="px-8 py-12 text-center">
                                <p class="text-slate-400 text-xs font-bold uppercase tracking-widest animate-pulse">Loading Loan Data...</p>
                            </td>
                        </tr>
                    {:else if loans.length === 0}
                        <tr>
                            <td colspan="6" class="px-8 py-12 text-center">
                                <p class="text-slate-400 text-xs font-bold uppercase tracking-widest">No loans found.</p>
                            </td>
                        </tr>
                    {:else}
                        {#each loans as loan}
                            <tr class="hover:bg-brand-surface/30 transition-colors group">
                                <td class="px-8 py-5">
                                    <span class="font-mono text-xs font-bold text-slate-400 group-hover:text-brand-primary transition-colors">#{loan.id.toString().padStart(6, '0')}</span>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-bold text-brand-dark">{loan.borrower_phone}</p>
                                    <p class="text-[10px] text-slate-400 font-bold uppercase tracking-widest">KYC Verified</p>
                                </td>
                                <td class="px-8 py-5 font-bold text-brand-dark">
                                    {formatCurrency(loan.amount)}
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-black text-brand-success">{formatCurrency(loan.balance)}</p>
                                </td>
                                <td class="px-8 py-5">
                                    <span class="px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider border {getStatusClass(loan.status)}">
                                        {loan.status}
                                    </span>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm text-slate-600 font-medium">{formatDate(loan.maturity_date)}</p>
                                    <p class="text-[10px] text-slate-400 uppercase font-bold tracking-widest">Final Settlement</p>
                                </td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
