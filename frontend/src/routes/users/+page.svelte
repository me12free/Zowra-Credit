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

<div class="space-y-6">
    <div class="flex justify-between items-center">
        <div>
            <h1 class="font-headline text-3xl font-bold text-slate-900">Users</h1>
            <p class="text-slate-500 mt-1">Manage all registered users and their roles</p>
        </div>
        <button class="bg-blue-600 text-white px-4 py-2 rounded-lg font-semibold text-sm flex items-center gap-2 hover:bg-blue-700 transition-colors shadow-lg shadow-blue-500/20">
            <span class="material-symbols-outlined text-lg">person_add</span>
            Add User
        </button>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden">
        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-slate-50 border-b border-slate-100">
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">User ID</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Phone Number</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Role</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500">Joined Date</th>
                        <th class="px-6 py-4 text-[11px] font-bold uppercase tracking-widest text-slate-500 text-right">Actions</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                    {#if loading}
                        <tr>
                            <td colspan="5" class="px-6 py-10 text-center text-slate-400">Loading users...</td>
                        </tr>
                    {:else if users.length === 0}
                        <tr>
                            <td colspan="5" class="px-6 py-10 text-center text-slate-400">No users found.</td>
                        </tr>
                    {:else}
                        {#each users as user}
                            <tr class="hover:bg-slate-50/50 transition-colors">
                                <td class="px-6 py-4">
                                    <span class="font-mono text-sm text-slate-500">#{user.id}</span>
                                </td>
                                <td class="px-6 py-4 font-semibold text-slate-900">{user.phone}</td>
                                <td class="px-6 py-4">
                                    <span class="px-2.5 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider
                                        {user.role === 'admin' ? 'bg-purple-100 text-purple-700' : 'bg-blue-100 text-blue-700'}">
                                        {user.role}
                                    </span>
                                </td>
                                <td class="px-6 py-4 text-sm text-slate-600">{formatDate(user.created_at)}</td>
                                <td class="px-6 py-4 text-right">
                                    <button class="text-slate-400 hover:text-blue-600 transition-colors">
                                        <span class="material-symbols-outlined text-xl">edit</span>
                                    </button>
                                </td>
                            </tr>
                        {/each}
                    {/if}
                </tbody>
            </table>
        </div>
    </div>
</div>
