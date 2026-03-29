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
            case 'repaid':
                return 'bg-brand-primary-10 text-brand-neutral border-brand-primary-20';
            case 'confirmed':
                return 'bg-brand-primary-10 text-brand-primary border-brand-primary-20';
            case 'pending':
                return 'bg-brand-primary-10 text-brand-neutral border-brand-primary-20';
            default:
                return 'border-brand-border bg-white text-brand-neutral';
        }
    }
</script>

<div class="space-y-8">
    <div class="flex justify-between items-end">
        <div>
            <h2 class="text-3xl font-extrabold font-headline tracking-tight text-brand-neutral mb-1">Loan Portfolio</h2>
            <p class="text-brand-neutral/70 font-body text-sm max-w-2xl leading-relaxed">Active credit tracking and repayment monitoring for all ecosystem disbursements.</p>
        </div>
        <button class="btn-primary flex items-center rounded-xl px-6 py-3 text-[11px] font-bold uppercase tracking-widest text-white transition-opacity hover:opacity-95">
            <span class="material-symbols-outlined text-sm mr-2">add_card</span> 
            Issue New Loan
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
                        placeholder="Filter by borrower..."
                        class="w-64 rounded-xl border border-brand-primary-20 bg-white py-2 pl-10 pr-4 text-sm text-brand-neutral transition-all focus:border-brand-primary-20 focus:outline-none focus:ring-2 focus:ring-brand-primary/30"
                    />
                </div>
            </div>
            <div class="text-[10px] font-bold text-slate-400 uppercase tracking-widest">
                Real-time Sync Active
            </div>
        </div>

        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="border-b border-brand-border bg-white">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Loan Reference</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Borrower</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Principal</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Outstanding</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Status</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Maturity</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-brand-border">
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
                            <tr class="group transition-colors hover:bg-brand-primary-10/50">
                                <td class="px-8 py-5">
                                    <span class="font-mono text-xs font-bold text-brand-neutral/45 transition-colors group-hover:text-brand-primary"
                                        >#{loan.id.toString().padStart(6, '0')}</span
                                    >
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-bold text-brand-neutral">{loan.borrower_phone}</p>
                                    <p class="text-[10px] text-slate-400 font-bold uppercase tracking-widest">KYC Verified</p>
                                </td>
                                <td class="px-8 py-5 font-bold text-brand-neutral">
                                    {formatCurrency(loan.amount)}
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm font-black text-brand-primary">{formatCurrency(loan.balance)}</p>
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
