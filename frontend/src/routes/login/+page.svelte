<script lang="ts">
    import { apiFetch } from '$lib/api';
    import { token } from '$lib/auth';
    import { goto } from '$app/navigation';

    let email = $state('');
    let password = $state('');
    let error = $state('');
    let loading = $state(false);

    async function handleLogin(e: SubmitEvent) {
        e.preventDefault();
        loading = true;
        error = '';
        try {
            const data = await apiFetch('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });
            token.set(data.access_token);
            goto('/');
        } catch (err: any) {
            error = err.message;
        } finally {
            loading = false;
        }
    }
</script>

<div class="font-body text-brand-dark min-h-screen flex flex-col bg-brand-bg">
    <main class="flex-grow flex items-center justify-center px-6 py-12 md:py-20">
        <div class="w-full max-w-[460px] flex flex-col items-center">
            <!-- Branding Header -->
            <div class="mb-12 text-center">
                <div class="inline-flex items-center gap-2.5 mb-6">
                    <div class="w-11 h-11 bg-gradient-to-br from-brand-primary to-brand-success rounded-xl flex items-center justify-center shadow-lg shadow-brand-primary/20">
                        <span class="material-symbols-outlined text-white text-2xl fill-1">account_balance_wallet</span>
                    </div>
                    <span class="font-headline text-2xl font-extrabold tracking-tight text-brand-dark">Zowra Credits</span>
                </div>
                <h1 class="font-headline text-3xl tracking-tight text-brand-dark mb-3 font-black">Login</h1>
                <p class="text-slate-500 font-medium max-w-xs mx-auto">Access your credit portfolio dashboard</p>
            </div>

            <!-- Login Card -->
            <div class="w-full bg-white rounded-2xl p-10 md:p-12 shadow-xl border border-brand-dark/5">
                <form onsubmit={handleLogin} class="space-y-6">
                    {#if error}
                        <div class="bg-red-50 text-red-600 p-4 rounded-xl text-sm font-medium border border-red-100">
                            {error}
                        </div>
                    {/if}
                    
                    <!-- Input Group: Email -->
                    <div class="space-y-2">
                        <label class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-500">Email Address</label>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-brand-primary transition-colors">mail</span>
                            <input 
                                bind:value={email}
                                required
                                class="w-full pl-12 pr-4 py-4 bg-brand-bg border border-brand-dark/10 rounded-xl focus:ring-4 focus:ring-brand-primary/5 focus:border-brand-primary/40 text-brand-dark transition-all font-medium placeholder:text-slate-400 text-sm" 
                                placeholder="name@company.com" 
                                type="email"
                            />
                        </div>
                    </div>

                    <!-- Input Group: Password -->
                    <div class="space-y-2">
                        <div class="flex justify-between items-end px-1">
                            <label class="block text-[11px] font-bold tracking-widest uppercase text-slate-500">Password</label>
                            <a class="text-[11px] font-bold text-brand-primary hover:text-brand-success uppercase tracking-wider transition-colors" href="/login">Forgot password?</a>
                        </div>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-brand-primary transition-colors">lock</span>
                            <input 
                                bind:value={password}
                                required
                                class="w-full pl-12 pr-4 py-4 bg-brand-bg border border-brand-dark/10 rounded-xl focus:ring-4 focus:ring-brand-primary/5 focus:border-brand-primary/40 text-brand-dark transition-all font-medium placeholder:text-slate-400 text-sm" 
                                placeholder="••••••••" 
                                type="password"
                            />
                        </div>
                    </div>

                    <!-- CTA Button -->
                    <button 
                        type="submit"
                        disabled={loading}
                        class="w-full bg-gradient-to-br from-brand-primary to-brand-success text-white py-4 rounded-xl font-bold flex items-center justify-center gap-2 shadow-xl shadow-brand-primary/20 hover:shadow-2xl hover:shadow-brand-primary/30 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98] transition-all mt-4 group disabled:opacity-70 disabled:cursor-not-allowed"
                    >
                        {loading ? 'Logging in...' : 'Login'}
                        <span class="material-symbols-outlined text-xl group-hover:translate-x-1 transition-transform">arrow_forward</span>
                    </button>
                </form>
            </div>

            <!-- Redirect & Footer Links -->
            <div class="mt-12 text-center space-y-6">
                <p class="font-medium text-slate-600 text-sm">
                    Don't have an account? 
                    <a class="text-brand-primary font-bold hover:underline ml-1.5" href="/signup">Sign Up</a>
                </p>
            </div>
        </div>
    </main>

    <!-- Background Decorative Elements -->
    <div class="fixed top-0 left-0 w-full h-full -z-10 pointer-events-none overflow-hidden">
        <div class="absolute top-[-15%] right-[-10%] w-[50%] h-[50%] rounded-full bg-brand-primary/5 blur-[140px]"></div>
        <div class="absolute bottom-[-15%] left-[-10%] w-[50%] h-[50%] rounded-full bg-brand-success/5 blur-[140px]"></div>
    </div>
</div>

<style>
    .fill-1 {
        font-variation-settings: 'FILL' 1;
    }
</style>
