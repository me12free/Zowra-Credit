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
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KES' }).format(amount);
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
            case 'repaid': return 'bg-emerald-100 text-emerald-700';
            case 'confirmed': return 'bg-blue-100 text-blue-700';
            case 'pending': return 'bg-amber-100 text-amber-700';
            default: return 'bg-slate-100 text-slate-700';
        }
    }
</script>

<div class="space-y-6">
    <div class="flex justify-between items-center">
        <div>
            <h1 class="font-headline text-3xl font-bold text-slate-900">Loans</h1>
            <p class="text-slate-500 mt-1">Monitor all loan applications and repayment statuses</p>
        </div>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-slate-50 border-b border-slate-100">
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Loan ID</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Borrower</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Amount</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Balance</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Status</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Maturity</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    {#if loading}
                        <tr>
                            <td colspan="6" class="px-6 py-10 text-center text-slate-400">Loading loans...</td>
                        </tr>
                    {:else if loans.length === 0}
                        <tr>
                            <td colspan="6" class="px-6 py-10 text-center text-slate-400">No loans found.</td>
                        </tr>
                    {:else}
                        {#each loans as loan}
                            <tr class="hover:bg-slate-50/50 transition-colors">
                                <td class="px-6 py-4 font-mono text-sm text-slate-500">#{loan.id}</td>
                                <td class="px-6 py-4 font-semibold text-slate-900">{loan.borrower_phone}</td>
                                <td class="px-6 py-4 text-slate-900 font-medium">{formatCurrency(loan.amount)}</td>
                                <td class="px-6 py-4 text-slate-600 font-medium">{formatCurrency(loan.balance)}</td>
                                <td class="px-6 py-4">
                                    <span class="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider {getStatusClass(loan.status)}">
                                        {loan.status}
                                    </span>
                                </td>
                                <td class="px-6 py-4 text-sm text-slate-600">{formatDate(loan.maturity_date)}</td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
