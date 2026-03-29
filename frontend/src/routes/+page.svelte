<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch, BASE_URL } from '$lib/api';
    import { toast } from '$lib/toast';
    import { getUserMessage } from '$lib/userMessage';

    let summary = $state({
        total_users: 0,
        total_loans: 0,
        total_payments: 0,
        total_disbursed: 0,
        total_repaid: 0,
        signature_revenue: 0,
        loan_status: {
            pending: 0,
            confirmed: 0,
            repaid: 0
        }
    });
    let loading = $state(true);
    let serverStatus = $state('CHECKING...');
    let statusColor = $state('text-slate-500');

    onMount(async () => {
        let summaryFailed = false;
        try {
            summary = await apiFetch('/admin/summary');
            toast.success('Dashboard loaded.');
        } catch (err) {
            summaryFailed = true;
            toast.error(getUserMessage(err));
        } finally {
            loading = false;
        }

        try {
            const res = await fetch(`${BASE_URL}/health`);
            if (res.ok) {
                serverStatus = 'ONLINE';
                statusColor = 'text-emerald-600';
            } else {
                serverStatus = 'DEGRADED';
                statusColor = 'text-amber-600';
            }
        } catch (err) {
            serverStatus = 'OFFLINE';
            statusColor = 'text-red-600';
            if (!summaryFailed) {
                toast.error(getUserMessage(err));
            }
        }
    });

    function formatCurrency(amount: number) {
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KSh' }).format(amount);
    }
</script>

<!-- Header Section -->
<section class="mb-10">
    <h2 class="text-3xl font-extrabold font-headline tracking-tight text-[#0f172a] mb-1">Dashboard Overview</h2>
    <p class="text-slate-500 font-body text-sm max-w-2xl leading-relaxed">Real-time financial integrity monitoring and global ledger health status for the Zowra ecosystem.</p>
</section>

<!-- KPI Grid -->
<section class="grid grid-cols-1 md:grid-cols-6 gap-6 mb-10">
    <!-- Widget: Tracked Money -->
    <div class="md:col-span-3 premium-card p-10 rounded-2xl relative overflow-hidden group">
        <div class="absolute top-0 right-0 w-32 h-32 bg-[#0058be]/5 rounded-full -mr-12 -mt-12 group-hover:scale-125 transition-transform duration-700"></div>
        <div class="relative z-10">
            <p class="text-[10px] font-bold text-slate-400 tracking-[0.15em] uppercase mb-4">Total Tracked Capital</p>
            <h3 class="text-4xl font-extrabold font-headline text-[#0f172a] tracking-tight">
                {loading ? 'KSh 0.00' : formatCurrency(summary.total_disbursed)}
            </h3>
        </div>
    </div>

    <!-- Widget: Signature Revenue -->
    <div class="md:col-span-3 premium-card p-10 rounded-2xl relative overflow-hidden group">
        <div class="absolute top-0 right-0 w-32 h-32 bg-emerald-500/5 rounded-full -mr-12 -mt-12 group-hover:scale-125 transition-transform duration-700"></div>
        <div class="relative z-10">
            <p class="text-[10px] font-bold text-slate-400 tracking-[0.15em] uppercase mb-4">Signature Revenue (1 KSh)</p>
            <h3 class="text-4xl font-extrabold font-headline text-[#0f172a] tracking-tight">
                {loading ? 'KSh 0.00' : formatCurrency(summary.signature_revenue)}
            </h3>
        </div>
    </div>

    <!-- Small Metrics -->
    <div class="md:col-span-2 premium-card p-8 rounded-2xl">
        <div class="w-12 h-12 bg-blue-50 text-[#0058be] rounded-xl flex items-center justify-center mb-6">
            <span class="material-symbols-outlined text-2xl">group</span>
        </div>
        <p class="text-[10px] font-bold text-slate-400 tracking-[0.15em] uppercase mb-2">Total Users</p>
        <h4 class="text-3xl font-bold font-headline text-[#0f172a]">{loading ? '0' : summary.total_users.toLocaleString()}</h4>
    </div>

    <div class="md:col-span-2 premium-card p-8 rounded-2xl">
        <div class="w-12 h-12 bg-blue-50 text-blue-600 rounded-xl flex items-center justify-center mb-6">
            <span class="material-symbols-outlined text-2xl">pending_actions</span>
        </div>
        <p class="text-[10px] font-bold text-slate-400 tracking-[0.15em] uppercase mb-2">Active Debts</p>
        <h4 class="text-3xl font-bold font-headline text-[#0f172a]">
            {loading ? '0' : (summary.loan_status.pending + summary.loan_status.confirmed).toLocaleString()}
        </h4>
    </div>

    <div class="md:col-span-2 premium-card p-8 rounded-2xl">
        <div class="w-12 h-12 bg-emerald-50 text-emerald-600 rounded-xl flex items-center justify-center mb-6">
            <span class="material-symbols-outlined text-2xl">check_circle</span>
        </div>
        <p class="text-[10px] font-bold text-slate-400 tracking-[0.15em] uppercase mb-2">Paid Debts</p>
        <h4 class="text-3xl font-bold font-headline text-[#0f172a]">{loading ? '0' : summary.loan_status.repaid.toLocaleString()}</h4>
    </div>
</section>

<!-- System Health Section -->
<section class="grid grid-cols-1 md:grid-cols-3 gap-6">
    <div class="premium-card p-8 rounded-2xl flex items-center space-x-6">
        <div class="w-12 h-12 rounded-full bg-emerald-50 flex items-center justify-center text-emerald-600 shrink-0">
            <span class="material-symbols-outlined text-2xl">dns</span>
        </div>
        <div>
            <h5 class="text-sm font-bold text-[#0f172a] mb-1">Ledger Server Status</h5>
            <p class="text-[11px] font-extrabold uppercase tracking-wider {statusColor}">{serverStatus}</p>
        </div>
    </div>

    <div class="premium-card p-8 rounded-2xl flex items-center space-x-6">
        <div class="w-12 h-12 rounded-full bg-blue-50 flex items-center justify-center text-[#0058be] shrink-0">
            <span class="material-symbols-outlined text-2xl">sync</span>
        </div>
        <div>
            <h5 class="text-sm font-bold text-[#0f172a] mb-1">Sync Latency</h5>
            <p class="text-[11px] text-[#0058be] font-extrabold uppercase tracking-wider">14ms Average</p>
        </div>
    </div>

    <div class="premium-card p-8 rounded-2xl flex items-center space-x-6">
        <div class="w-12 h-12 rounded-full bg-slate-50 flex items-center justify-center text-slate-500 shrink-0">
            <span class="material-symbols-outlined text-2xl">history</span>
        </div>
        <div>
            <h5 class="text-sm font-bold text-[#0f172a] mb-1">Last Global Audit</h5>
            <p class="text-[11px] text-slate-500 font-extrabold uppercase tracking-wider">Completed 4h ago</p>
        </div>
    </div>
</section>
