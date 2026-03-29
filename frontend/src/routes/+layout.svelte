<script lang="ts">
    import '../app.css';
    import { page } from '$app/stores';
    import { token, logout } from '$lib/auth';
    import { goto } from '$app/navigation';
    import { onMount } from 'svelte';

    let { children } = $props();

    onMount(() => {
        if (!$token && $page.url.pathname !== '/login' && $page.url.pathname !== '/signup') {
            goto('/login');
        }
    });

    const menuItems = [
        { name: 'Dashboard', icon: 'dashboard', href: '/' },
        { name: 'Users', icon: 'group', href: '/users' },
        { name: 'Loans', icon: 'account_balance', href: '/loans' },
        { name: 'Transactions', icon: 'receipt_long', href: '/transactions' },
        { name: 'Revenue', icon: 'monitoring', href: '/revenue' }
    ];

    function handleLogout() {
        logout();
        goto('/login');
    }

    const isAuthPage = $derived($page.url.pathname === '/login' || $page.url.pathname === '/signup');
</script>

<svelte:head>
    <link href="https://fonts.googleapis.com" rel="preconnect" />
    <link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect" />
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap" rel="stylesheet" />
    <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />
</svelte:head>

{#if isAuthPage}
    {@render children()}
{:else}
    <div class="flex min-h-screen bg-slate-50 font-body text-slate-900">
        <!-- Sidebar -->
        <aside class="fixed left-0 top-0 z-50 flex h-screen w-64 flex-col border-r border-white/5 bg-[#070b14] py-8">
            <div class="mb-10 px-7">
                <h1 class="font-headline text-xl font-extrabold tracking-tight text-white">Zowra Credits</h1>
                <p class="font-label mt-1.5 text-[10px] font-bold uppercase tracking-[0.2em] text-slate-300">Systems v1.0</p>
            </div>
            
            <nav class="flex-1 space-y-2 px-3">
                {#each menuItems as item}
                    <a 
                        href={item.href} 
                        class="group relative flex items-center rounded-lg px-4 py-3.5 transition-all duration-200 
                        {$page.url.pathname === item.href ? 'bg-[#3b82f6] font-bold text-white shadow-lg shadow-blue-500/50' : 'font-semibold text-slate-200 hover:bg-white/10 hover:text-white'}"
                    >
                        {#if $page.url.pathname === item.href}
                            <span class="absolute left-0 top-0 h-full w-1 rounded-r-lg bg-white"></span>
                        {/if}
                        <span class="material-symbols-outlined mr-3 text-xl { $page.url.pathname === item.href ? 'fill-1' : 'group-hover:scale-110 transition-transform'}">
                            {item.icon}
                        </span>
                        <span class="font-label text-xs uppercase tracking-widest">{item.name}</span>
                    </a>
                {/each}
            </nav>

            <div class="px-3 mt-auto">
                <button 
                    onclick={handleLogout}
                    class="flex w-full items-center rounded-lg px-4 py-3.5 font-semibold text-slate-400 transition-all duration-200 hover:bg-red-500/10 hover:text-red-400 group"
                >
                    <span class="material-symbols-outlined mr-3 text-xl group-hover:scale-110 transition-transform">logout</span>
                    <span class="font-label text-xs uppercase tracking-widest">Logout</span>
                </button>
            </div>
        </aside>

        <!-- Main Content -->
        <main class="ml-64 flex-1 p-8">
            {@render children()}
        </main>
    </div>
{/if}

<style>
    .fill-1 {
        font-variation-settings: 'FILL' 1;
    }
</style>
