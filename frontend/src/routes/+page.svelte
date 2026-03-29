<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch, BASE_URL } from '$lib/api';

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
    let statusColor = $state('text-brand-neutral/60');

    onMount(async () => {
        try {
            summary = await apiFetch('/admin/summary');
        } catch (err) {
            console.error('Failed to fetch summary:', err);
        } finally {
            loading = false;
        }

        try {
            const res = await fetch(`${BASE_URL}/health`);
            if (res.ok) {
                serverStatus = 'ONLINE';
                statusColor = 'text-brand-primary';
            } else {
                serverStatus = 'DEGRADED';
                statusColor = 'text-brand-neutral';
            }
        } catch (err) {
            serverStatus = 'OFFLINE';
            statusColor = 'text-red-600';
        }
    });

    function formatCurrency(amount: number) {
        return new Intl.NumberFormat('en-KE', { style: 'currency', currency: 'KSh' }).format(amount);
    }
</script>

<!-- Header Section -->
<section class="mb-12">
    <h2 class="text-3xl font-extrabold font-headline tracking-tight text-brand-neutral mb-2">Dashboard Overview</h2>
    <p class="text-brand-neutral/70 font-body text-sm max-w-2xl leading-relaxed">
        Real-time financial integrity monitoring and global ledger health status for the Zowra ecosystem.
    </p>
</section>

<!-- KPI Grid -->
<section class="grid grid-cols-1 md:grid-cols-6 gap-8 mb-12">
    <!-- Widget: Tracked Money -->
    <div class="md:col-span-3 premium-card rounded-2xl border-brand-primary/15 p-10">
        <div>
            <p class="text-[10px] font-bold text-brand-neutral/50 tracking-[0.15em] uppercase mb-4">Total Tracked Capital</p>
            <h3 class="text-4xl font-extrabold font-headline text-brand-neutral tracking-tight">
                {loading ? 'KSh 0.00' : formatCurrency(summary.total_disbursed)}
            </h3>
        </div>
    </div>

    <!-- Widget: Signature Revenue -->
    <div class="md:col-span-3 premium-card rounded-2xl border-brand-primary/15 p-10">
        <div>
            <p class="text-[10px] font-bold text-brand-neutral/50 tracking-[0.15em] uppercase mb-4">Signature Revenue (1 KSh)</p>
            <h3 class="text-4xl font-extrabold font-headline text-brand-neutral tracking-tight">
                {loading ? 'KSh 0.00' : formatCurrency(summary.signature_revenue)}
            </h3>
        </div>
    </div>

    <!-- Small Metrics -->
    <div class="md:col-span-2 premium-card rounded-2xl p-8">
        <div
            class="mb-6 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-primary-10 text-brand-primary"
        >
            <span class="material-symbols-outlined text-2xl">group</span>
        </div>
        <p class="text-[10px] font-bold text-brand-neutral/50 tracking-[0.15em] uppercase mb-2">Total Users</p>
        <h4 class="text-3xl font-bold font-headline text-brand-neutral">
            {loading ? '0' : summary.total_users.toLocaleString()}
        </h4>
    </div>

    <div class="md:col-span-2 premium-card rounded-2xl p-8">
        <div
            class="mb-6 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-primary-10 text-brand-primary"
        >
            <span class="material-symbols-outlined text-2xl">pending_actions</span>
        </div>
        <p class="text-[10px] font-bold text-brand-neutral/50 tracking-[0.15em] uppercase mb-2">Active Debts</p>
        <h4 class="text-3xl font-bold font-headline text-brand-neutral">
            {loading ? '0' : (summary.loan_status.pending + summary.loan_status.confirmed).toLocaleString()}
        </h4>
    </div>

    <div class="md:col-span-2 premium-card rounded-2xl p-8">
        <div
            class="mb-6 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-primary-10 text-brand-primary"
        >
            <span class="material-symbols-outlined text-2xl">check_circle</span>
        </div>
        <p class="text-[10px] font-bold text-brand-neutral/50 tracking-[0.15em] uppercase mb-2">Paid Debts</p>
        <h4 class="text-3xl font-bold font-headline text-brand-neutral">
            {loading ? '0' : summary.loan_status.repaid.toLocaleString()}
        </h4>
    </div>
</section>

<!-- System Health Section -->
<section class="grid grid-cols-1 md:grid-cols-3 gap-8">
    <div class="premium-card flex items-center space-x-6 rounded-2xl p-8">
        <div
            class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-primary-10 text-brand-primary"
        >
            <span class="material-symbols-outlined text-2xl">dns</span>
        </div>
        <div>
            <h5 class="mb-1 text-sm font-bold text-brand-neutral">Ledger Server Status</h5>
            <p class="text-[11px] font-extrabold uppercase tracking-wider {statusColor}">{serverStatus}</p>
        </div>
    </div>

    <div class="premium-card flex items-center space-x-6 rounded-2xl p-8">
        <div
            class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full bg-brand-primary-10 text-brand-primary"
        >
            <span class="material-symbols-outlined text-2xl">sync</span>
        </div>
        <div>
            <h5 class="mb-1 text-sm font-bold text-brand-neutral">Sync Latency</h5>
            <p class="text-[11px] font-extrabold uppercase tracking-wider text-brand-primary">14ms Average</p>
        </div>
    </div>

    <div class="premium-card flex items-center space-x-6 rounded-2xl p-8">
        <div
            class="flex h-12 w-12 shrink-0 items-center justify-center rounded-full border border-brand-border bg-white text-brand-neutral/55"
        >
            <span class="material-symbols-outlined text-2xl">history</span>
        </div>
        <div>
            <h5 class="mb-1 text-sm font-bold text-brand-neutral">Last Global Audit</h5>
            <p class="text-[11px] font-extrabold uppercase tracking-wider text-brand-neutral/60">Completed 4h ago</p>
        </div>
    </div>
</section>
