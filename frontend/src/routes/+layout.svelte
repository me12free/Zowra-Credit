<script lang="ts">
    import '../app.css';
    import { page } from '$app/stores';
    import { token, logout } from '$lib/auth';
    import { goto } from '$app/navigation';
    import { onMount } from 'svelte';
    import Toaster from '$lib/Toaster.svelte';
    import { toast } from '$lib/toast';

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
        { name: 'Revenue', icon: 'gavel', href: '/revenue' }
    ];

    function handleLogout() {
        logout();
        toast.info('You have been signed out.');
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

<Toaster />

{#if isAuthPage}
    {@render children()}
{:else}
    <div class="flex min-h-screen bg-[#f8fafc] font-body text-[#0f172a]">
        <!-- SideNavBar -->
        <aside class="h-screen w-64 fixed left-0 top-0 bg-[#070b14] flex flex-col py-8 z-50 border-r border-white/5">
            <div class="px-7 mb-10">
                <h1 class="text-xl font-extrabold tracking-tight text-white font-headline">Zowra Credits</h1>
                <p class="text-[10px] text-slate-300 font-label tracking-[0.2em] mt-1.5 uppercase font-bold">Systems v1.0</p>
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

            <div class="px-4 mt-auto">
                <div class="flex items-center space-x-3 p-4 rounded-xl bg-white/5 border border-white/10">
                    <img alt="Admin User Avatar" class="w-10 h-10 rounded-full object-cover ring-2 ring-blue-500/50" src="https://lh3.googleusercontent.com/aida-public/AB6AXuCOrAp534bAWiW5VwwpKjEjj7oVXY9EUp3nrmLoAA2ZAgiRkyRtB8HDWpydbln1lqByeVG1uNxL0Xlwksqn1XRmwI2bT4JDPlu0irw4VwlUiNhC0htYNNFehiA6N5H5YDHarx79uJsoJP98_FCjnzC-np-r9bLGLq1oFVuTZ1mOhhNKWW5pC0hD2BtEXl_Ead-N5teqBfcnWam98vU_yWHHW5g-erpqXgZ0A">
                    <div class="overflow-hidden">
                        <p class="text-[12px] font-bold text-white truncate leading-tight">Admin User</p>
                        <p class="text-[9px] text-slate-300 truncate font-bold tracking-wider uppercase">Super Admin</p>
                    </div>
                </div>
                <button 
                    onclick={handleLogout}
                    class="mt-4 flex w-full items-center rounded-lg px-4 py-3.5 font-semibold text-slate-400 transition-all duration-200 hover:bg-red-500/10 hover:text-red-400 group"
                >
                    <span class="material-symbols-outlined mr-3 text-xl group-hover:scale-110 transition-transform">logout</span>
                    <span class="font-label text-xs uppercase tracking-widest">Logout</span>
                </button>
            </div>
        </aside>

        <!-- TopNavBar -->
        <header class="fixed top-0 right-0 w-[calc(100%-16rem)] h-16 bg-white/80 backdrop-blur-md flex items-center px-8 z-40 border-b border-slate-200/60 justify-end">
            <div class="flex items-center space-x-6">
                <div class="flex items-center space-x-2">
                    <button class="p-2 text-slate-400 hover:text-[#0058be] transition-colors bg-slate-50 rounded-lg hover:bg-blue-50">
                        <span class="material-symbols-outlined text-xl">help_outline</span>
                    </button>
                    <button class="p-2 text-slate-400 hover:text-[#0058be] transition-colors bg-slate-50 rounded-lg hover:bg-blue-50">
                        <span class="material-symbols-outlined text-xl">settings</span>
                    </button>
                </div>
                <div class="h-6 w-[1px] bg-slate-200"></div>
                <button class="bg-gradient-to-br from-[#0058be] to-[#2170e4] text-white text-[10px] font-bold px-5 py-2.5 rounded-lg shadow-md shadow-blue-500/20 hover:shadow-lg hover:shadow-blue-500/30 transition-all flex items-center tracking-widest uppercase">
                    <span class="material-symbols-outlined text-sm mr-2">admin_panel_settings</span> 
                    Admin Panel
                </button>
            </div>
        </header>

        <!-- Main Content -->
        <main class="ml-64 pt-24 px-10 pb-12 flex-1">
            {@render children()}
        </main>
    </div>
{/if}

<style>
    .fill-1 {
        font-variation-settings: 'FILL' 1;
    }
</style>
