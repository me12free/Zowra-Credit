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
        { name: 'Revenue', icon: 'gavel', href: '/revenue' }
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
    <div class="flex min-h-screen bg-white font-body text-brand-neutral">
        <!-- SideNavBar -->
        <aside
            class="h-screen w-64 fixed left-0 top-0 z-50 flex flex-col border-r border-white/10 bg-brand-sidebar py-8"
        >
            <div class="px-7 mb-10">
                <img
                    src="/logo_no_backg.png"
                    alt="Zowra Credits"
                    class="h-14 w-auto max-w-[min(100%,17rem)] object-contain object-left sm:h-[3.75rem]"
                    width="272"
                    height="60"
                />
            </div>

            <nav class="flex-1 space-y-2 px-3">
                {#each menuItems as item}
                    <a
                        href={item.href}
                        class="group relative flex items-center rounded-lg px-4 py-3.5 transition-all duration-200 {$page.url.pathname === item.href
                            ? 'bg-brand-primary font-bold text-white'
                            : 'font-semibold text-slate-300 hover:bg-white/10 hover:text-white'}"
                    >
                        <span
                            class="material-symbols-outlined mr-3 text-xl {$page.url.pathname === item.href
                                ? 'fill-1'
                                : 'group-hover:scale-110 transition-transform'}"
                        >
                            {item.icon}
                        </span>
                        <span class="font-label text-xs uppercase tracking-widest">{item.name}</span>
                    </a>
                {/each}
            </nav>

            <div class="px-4 mt-auto">
                <div class="flex items-center space-x-3 rounded-xl border border-white/10 bg-white/5 p-4">
                    <div
                        class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-white/10 ring-2 ring-brand-primary/30"
                        aria-hidden="true"
                    >
                        <span class="material-symbols-outlined fill-1 text-3xl text-white">account_circle</span>
                    </div>
                    <div class="overflow-hidden">
                        <p class="truncate text-[12px] font-bold leading-tight text-white">Admin User</p>
                        <p class="truncate text-[9px] font-bold uppercase tracking-wider text-slate-400">Super Admin</p>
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
        <header
            class="fixed top-0 right-0 z-40 flex h-16 w-[calc(100%-16rem)] items-center justify-end border-b border-brand-border bg-white/90 px-8 backdrop-blur-md"
        >
            <div class="flex items-center space-x-6">
                <div class="flex items-center space-x-2">
                    <button
                        type="button"
                        class="rounded-lg border border-brand-primary-20 p-2 text-brand-neutral/60 transition-colors hover:bg-brand-primary-10 hover:text-brand-primary"
                    >
                        <span class="material-symbols-outlined text-xl">help_outline</span>
                    </button>
                    <button
                        type="button"
                        class="rounded-lg border border-brand-primary-20 p-2 text-brand-neutral/60 transition-colors hover:bg-brand-primary-10 hover:text-brand-primary"
                    >
                        <span class="material-symbols-outlined text-xl">settings</span>
                    </button>
                </div>
                <div class="h-6 w-px bg-brand-border"></div>
                <button
                    type="button"
                    class="flex items-center rounded-lg bg-brand-primary px-5 py-2.5 text-[10px] font-bold uppercase tracking-widest text-white shadow-[0_2px_12px_rgba(32,146,106,0.08)] transition-opacity hover:opacity-95"
                >
                    <span class="material-symbols-outlined mr-2 text-sm">admin_panel_settings</span>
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
