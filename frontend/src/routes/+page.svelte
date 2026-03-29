<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';

    let summary = $state({
        total_loans_count: 0,
        active_loans_count: 0,
        total_principal_disbursed: 0,
        total_repaid_amount: 0,
        total_outstanding_balance: 0,
        pending_acceptance_count: 0
    });
    let loading = $state(true);

    onMount(async () => {
        try {
            summary = await apiFetch('/admin/summary');
        } catch (err) {
            console.error('Failed to fetch summary:', err);
        } finally {
            loading = false;
        }
    });

    function formatCurrency(amount: number) {
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KES' }).format(amount);
    }
</script>

<div class="space-y-8">
    <div class="flex justify-between items-center">
        <div>
            <h1 class="font-headline text-3xl font-bold text-slate-900">Dashboard</h1>
            <p class="text-slate-500 mt-1">Overview of the credit portfolio performance</p>
        </div>
        <div class="flex gap-3">
            <button class="bg-white border border-slate-200 px-4 py-2 rounded-lg font-semibold text-sm flex items-center gap-2 hover:bg-slate-50 transition-colors">
                <span class="material-symbols-outlined text-lg">calendar_today</span>
                Last 30 Days
            </button>
            <button class="bg-blue-600 text-white px-4 py-2 rounded-lg font-semibold text-sm flex items-center gap-2 hover:bg-blue-700 transition-colors shadow-lg shadow-blue-500/20">
                <span class="material-symbols-outlined text-lg">download</span>
                Export Report
            </button>
        </div>
    </div>

    <!-- Stats Grid -->
    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div class="premium-card p-6 rounded-2xl">
            <div class="flex justify-between items-start">
                <div class="w-12 h-12 bg-blue-50 text-blue-600 rounded-xl flex items-center justify-center">
                    <span class="material-symbols-outlined text-2xl fill-1">payments</span>
                </div>
                <span class="text-emerald-500 text-xs font-bold bg-emerald-50 px-2 py-1 rounded-full">+12.5%</span>
            </div>
            <div class="mt-4">
                <p class="text-slate-500 text-xs font-bold uppercase tracking-widest">Total Disbursed</p>
                <h3 class="text-2xl font-black text-slate-900 mt-1">{loading ? '...' : formatCurrency(summary.total_principal_disbursed)}</h3>
            </div>
        </div>

        <div class="premium-card p-6 rounded-2xl">
            <div class="flex justify-between items-start">
                <div class="w-12 h-12 bg-emerald-50 text-emerald-600 rounded-xl flex items-center justify-center">
                    <span class="material-symbols-outlined text-2xl fill-1">account_balance_wallet</span>
                </div>
            </div>
            <div class="mt-4">
                <p class="text-slate-500 text-xs font-bold uppercase tracking-widest">Total Repaid</p>
                <h3 class="text-2xl font-black text-slate-900 mt-1">{loading ? '...' : formatCurrency(summary.total_repaid_amount)}</h3>
            </div>
        </div>

        <div class="premium-card p-6 rounded-2xl">
            <div class="flex justify-between items-start">
                <div class="w-12 h-12 bg-amber-50 text-amber-600 rounded-xl flex items-center justify-center">
                    <span class="material-symbols-outlined text-2xl fill-1">pending_actions</span>
                </div>
            </div>
            <div class="mt-4">
                <p class="text-slate-500 text-xs font-bold uppercase tracking-widest">Outstanding</p>
                <h3 class="text-2xl font-black text-slate-900 mt-1">{loading ? '...' : formatCurrency(summary.total_outstanding_balance)}</h3>
            </div>
        </div>

        <div class="premium-card p-6 rounded-2xl">
            <div class="flex justify-between items-start">
                <div class="w-12 h-12 bg-purple-50 text-purple-600 rounded-xl flex items-center justify-center">
                    <span class="material-symbols-outlined text-2xl fill-1">group</span>
                </div>
            </div>
            <div class="mt-4">
                <p class="text-slate-500 text-xs font-bold uppercase tracking-widest">Active Loans</p>
                <h3 class="text-2xl font-black text-slate-900 mt-1">{loading ? '...' : summary.active_loans_count}</h3>
            </div>
        </div>
    </div>

    <!-- Additional Info -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div class="premium-card p-8 rounded-2xl">
            <h3 class="font-headline text-xl font-bold text-slate-900">Portfolio Health</h3>
            <div class="mt-6 space-y-4">
                <div>
                    <div class="flex justify-between text-sm mb-2">
                        <span class="font-semibold text-slate-600">Repayment Rate</span>
                        <span class="font-bold text-blue-600">
                            {summary.total_principal_disbursed > 0 
                                ? ((summary.total_repaid_amount / summary.total_principal_disbursed) * 100).toFixed(1) 
                                : 0}%
                        </span>
                    </div>
                    <div class="w-full h-2 bg-slate-100 rounded-full overflow-hidden">
                        <div 
                            class="h-full bg-blue-600 rounded-full" 
                            style="width: {summary.total_principal_disbursed > 0 ? (summary.total_repaid_amount / summary.total_principal_disbursed) * 100 : 0}%"
                        ></div>
                    </div>
                </div>
            </div>
        </div>

        <div class="premium-card p-8 rounded-2xl">
            <h3 class="font-headline text-xl font-bold text-slate-900">Recent Activity</h3>
            <div class="mt-6">
                <p class="text-slate-500 text-sm">Real-time charts and activity feeds would be integrated here.</p>
            </div>
        </div>
    </div>
</div>
