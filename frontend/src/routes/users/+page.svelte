<script lang="ts">
    import { onMount } from 'svelte';
    import { apiFetch } from '$lib/api';
    import { toast } from '$lib/toast';
    import type { AdminUser } from '$lib/types';
    import { getUserMessage } from '$lib/userMessage';

    let users = $state<AdminUser[]>([]);
    let loading = $state(true);

    onMount(async () => {
        try {
            users = await apiFetch('/admin/users');
            toast.success('Users list updated.');
        } catch (err) {
            toast.error(getUserMessage(err));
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
            <h2 class="text-3xl font-extrabold font-headline tracking-tight text-[#0f172a] mb-1">User Management</h2>
            <p class="text-slate-500 font-body text-sm max-w-2xl leading-relaxed">View and manage the directory of farmers, lenders, and staff within the Zowra ecosystem.</p>
        </div>
        <button class="bg-gradient-to-br from-[#0058be] to-[#2170e4] text-white text-[11px] font-bold px-6 py-3 rounded-xl shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30 transition-all flex items-center tracking-widest uppercase">
            <span class="material-symbols-outlined text-sm mr-2">person_add</span> 
            Add New User
        </button>
    </div>

    <div class="premium-card rounded-2xl overflow-hidden border border-slate-100 bg-white">
        <div class="p-6 border-b border-slate-50 flex items-center justify-between bg-slate-50/30">
            <div class="flex items-center gap-4">
                <div class="relative">
                    <span class="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-lg">search</span>
                    <input type="text" placeholder="Search by phone or ID..." class="pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-xl text-sm focus:ring-4 focus:ring-blue-500/5 focus:border-blue-500/20 w-64 transition-all">
                </div>
                <button class="p-2 text-slate-500 hover:bg-white rounded-lg border border-transparent hover:border-slate-200 transition-all">
                    <span class="material-symbols-outlined">filter_list</span>
                </button>
            </div>
            <div class="text-xs font-bold text-slate-400 uppercase tracking-widest">
                Showing {users.length} Total Users
            </div>
        </div>

        <div class="overflow-x-auto">
            <table class="w-full text-left">
                <thead>
                    <tr class="bg-white border-b border-slate-50">
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Identity</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Account Role</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Registration</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400">Status</th>
                        <th class="px-8 py-4 text-[10px] font-bold uppercase tracking-[0.15em] text-slate-400 text-right">Actions</th>
                    </tr>
                </thead>
                <tbody class="divide-y divide-slate-50">
                    {#if loading}
                        <tr>
                            <td colspan="5" class="px-8 py-12 text-center">
                                <div class="flex flex-col items-center">
                                    <span class="material-symbols-outlined text-4xl text-slate-200 animate-pulse mb-2">account_circle</span>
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
                            <tr class="hover:bg-slate-50/50 transition-colors group">
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-4">
                                        <div class="w-10 h-10 rounded-full bg-slate-100 flex items-center justify-center text-slate-400 font-bold text-xs group-hover:bg-[#0058be]/10 group-hover:text-[#0058be] transition-colors">
                                            {user.phone.slice(-2)}
                                        </div>
                                        <div>
                                            <p class="text-sm font-bold text-[#0f172a]">{user.phone}</p>
                                            <p class="text-[10px] text-slate-400 font-mono tracking-tight">UID: #{user.id.toString().padStart(5, '0')}</p>
                                        </div>
                                    </div>
                                </td>
                                <td class="px-8 py-5">
                                    <span class="px-3 py-1 rounded-full text-[10px] font-bold uppercase tracking-wider
                                        {user.role === 'admin' ? 'bg-purple-50 text-purple-600 border border-purple-100' : 'bg-blue-50 text-[#0058be] border border-blue-100'}">
                                        {user.role}
                                    </span>
                                </td>
                                <td class="px-8 py-5">
                                    <p class="text-sm text-slate-600 font-medium">{formatDate(user.created_at)}</p>
                                    <p class="text-[10px] text-slate-400 uppercase font-bold tracking-widest">Global Entry</p>
                                </td>
                                <td class="px-8 py-5">
                                    <div class="flex items-center gap-2">
                                        <div class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></div>
                                        <span class="text-[10px] font-bold text-emerald-600 uppercase tracking-widest">Active</span>
                                    </div>
                                </td>
                                <td class="px-8 py-5 text-right">
                                    <div class="flex justify-end gap-2">
                                        <button class="p-2 text-slate-400 hover:text-[#0058be] hover:bg-[#0058be]/5 rounded-lg transition-all">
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
