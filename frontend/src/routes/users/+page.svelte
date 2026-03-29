<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';

    let users = $state([]);
    let loading = $state(true);

    onMount(async () => {
        try {
            users = await apiFetch('/admin/users');
        } catch (err) {
            console.error('Failed to fetch users:', err);
        } finally {
            loading = false;
        }
    });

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
            <h2 class="text-3xl font-extrabold font-headline tracking-tight text-brand-neutral mb-1">User Management</h2>
            <p class="text-brand-neutral/70 font-body text-sm max-w-2xl leading-relaxed">View and manage the directory of farmers, lenders, and staff within the Zowra ecosystem.</p>
        </div>
        <button class="btn-primary flex items-center rounded-xl px-6 py-3 text-[11px] font-bold uppercase tracking-widest text-white transition-opacity hover:opacity-95">
            <span class="material-symbols-outlined text-sm mr-2">person_add</span> 
            Add New User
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
                        placeholder="Search by phone or ID..."
                        class="w-64 rounded-xl border border-brand-primary-20 bg-white py-2 pl-10 pr-4 text-sm text-brand-neutral transition-all focus:border-brand-primary-20 focus:outline-none focus:ring-2 focus:ring-brand-primary/30"
                    />
                </div>
                <button
                    type="button"
                    class="rounded-lg border border-transparent p-2 text-brand-neutral/60 transition-all hover:border-brand-border hover:bg-white"
                >
                    <span class="material-symbols-outlined">filter_list</span>
                </button>
            </div>
            <div class="text-xs font-bold uppercase tracking-widest text-brand-neutral/50">
                Showing {users.length} Total Users
            </div>
        </div>

        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="border-b border-brand-border bg-white">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Identity</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Account Role</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Registration</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Status</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400 text-right">Actions</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-brand-border">
                    {#if loading}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <div class="flex flex-col items-center">
                                    <span class="material-symbols-outlined mb-2 animate-pulse text-4xl text-brand-primary-40"
                                        >account_circle</span
                                    >
                                    <p class="text-slate-400 text-xs font-bold uppercase tracking-widest">Loading User Directory...</p>
                                </div>
                            </td>
                        </tr>
                    {:else if users.length === 0}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <p class="text-slate-400 text-xs font-bold uppercase tracking-widest">No users found in the system.</p>
                            </td>
                        </tr>
                    {:else}
                        {#each users as user}
                            <tr class="group transition-colors hover:bg-brand-primary-10/50">
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-4">
                                        <div
                                            class="flex h-10 w-10 items-center justify-center rounded-full bg-brand-primary-10 text-xs font-bold text-brand-neutral/50 transition-colors group-hover:bg-brand-primary/10 group-hover:text-brand-primary"
                                        >
                                            {user.phone.slice(-2)}
                                        </div>
                                        <div>
                                            <p class="text-sm font-bold text-brand-neutral">{user.phone}</p>
                                            <p class="text-[10px] text-slate-400 font-mono tracking-tight">UID: #{user.id.toString().padStart(5, '0')}</p>
                                        </div>
                                    </div>
                                </td>
                                <td class="px-8 py-5">
                                    <span class="rounded-full border px-3 py-1 text-[10px] font-bold uppercase tracking-wider
                                        {user.role === 'admin'
                                            ? 'border-brand-primary bg-white text-brand-primary'
                                            : 'border-brand-primary-20 bg-brand-primary-10 text-brand-neutral'}">
                                        {user.role}
                                    </span>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm text-slate-600 font-medium">{formatDate(user.created_at)}</p>
                                    <p class="text-[10px] text-slate-400 uppercase font-bold tracking-widest">Global Entry</p>
                                </td>
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-2">
                                        <div class="h-1.5 w-1.5 animate-pulse rounded-full bg-brand-primary"></div>
                                        <span class="text-[10px] font-bold uppercase tracking-widest text-brand-primary">Active</span>
                                    </div>
                                </td>
                                <td class="px-8 py-5 text-right">
                                    <div class="flex justify-end gap-2">
                                        <button
                                            type="button"
                                            class="rounded-lg p-2 text-brand-neutral/45 transition-all hover:bg-brand-primary-10 hover:text-brand-primary"
                                        >
                                            <span class="material-symbols-outlined text-xl">edit</span>
                                        </button>
                                        <button class="p-2 text-slate-400 hover:text-red-600 hover:bg-red-50 rounded-lg transition-all">
                                            <span class="material-symbols-outlined text-xl">delete</span>
                                        </button>
                                    </div>
                                </td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
