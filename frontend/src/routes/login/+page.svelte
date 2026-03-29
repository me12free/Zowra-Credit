<script lang="ts">
    import { apiFetch } from '$lib/api';
    import { token } from '$lib/auth';
    import { goto } from '$app/navigation';
    import { toast } from '$lib/toast';
    import { getUserMessage } from '$lib/userMessage';

    let email = $state('');
    let password = $state('');
    let showPassword = $state(false);
    let loading = $state(false);

    async function handleLogin(e: SubmitEvent) {
        e.preventDefault();
        loading = true;
        try {
            const data = await apiFetch('/auth/login', {
                method: 'POST',
                body: JSON.stringify({ email, password })
            });
            token.set(data.access_token);
            toast.success("Welcome back — you're signed in.");
            goto('/');
        } catch (err) {
            toast.error(getUserMessage(err));
        } finally {
            loading = false;
        }
    }
</script>

<div class="font-body text-slate-900 min-h-screen flex flex-col bg-slate-50">
    <main class="flex-grow flex items-center justify-center px-6 py-12 md:py-20">
        <div class="w-full max-w-[460px] flex flex-col items-center">
            <!-- Branding Header -->
            <div class="mb-12 text-center">
                <div class="inline-flex items-center gap-2.5 mb-6">
                    <div class="w-11 h-11 bg-gradient-to-br from-[#0058be] to-[#2170e4] rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20">
                        <span class="material-symbols-outlined text-white text-2xl fill-1">account_balance_wallet</span>
                    </div>
                    <span class="font-headline text-2xl font-extrabold tracking-tight text-[#111c2d]">Zowra Credits</span>
                </div>
                <h1 class="font-headline text-3xl tracking-tight text-slate-900 mb-3 font-black">Login</h1>
                <p class="text-slate-500 font-medium max-w-xs mx-auto">Access your credit portfolio dashboard</p>
            </div>

            <!-- Login Card -->
            <div class="w-full bg-white rounded-2xl p-10 md:p-12 shadow-[0_20px_50px_rgba(0,0,0,0.05)] border border-slate-100">
                <form onsubmit={handleLogin} class="space-y-6">
                    <!-- Input Group: Email (label wraps control for a11y) -->
                    <label class="block space-y-2">
                        <span class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-500">Email Address</span>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors" aria-hidden="true">mail</span>
                            <input 
                                id="login-email"
                                name="email"
                                autocomplete="email"
                                bind:value={email}
                                required
                                class="w-full pl-12 pr-4 py-4 bg-white border border-slate-200 rounded-xl focus:ring-4 focus:ring-blue-500/5 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-400 text-sm" 
                                placeholder="name@company.com" 
                                type="email"
                            />
                        </div>
                    </label>

                    <!-- Password: label wraps field; link stays outside label -->
                    <div class="space-y-2">
                        <div class="flex justify-between items-end px-1">
                            <span class="block text-[11px] font-bold tracking-widest uppercase text-slate-500">Password</span>
                            <a class="text-[11px] font-bold text-[#0058be] hover:text-[#2170e4] uppercase tracking-wider transition-colors" href="/login">Forgot password?</a>
                        </div>
                        <label class="block">
                            <span class="sr-only">Password</span>
                            <div class="relative group">
                                <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors pointer-events-none" aria-hidden="true">lock</span>
                                <input 
                                    id="login-password"
                                    name="password"
                                    autocomplete="current-password"
                                    bind:value={password}
                                    required
                                    class="w-full pl-12 pr-12 py-4 bg-white border border-slate-200 rounded-xl focus:ring-4 focus:ring-blue-500/5 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-400 text-sm" 
                                    placeholder="••••••••" 
                                    type={showPassword ? 'text' : 'password'}
                                />
                                <button
                                    type="button"
                                    class="absolute right-2 top-1/2 -translate-y-1/2 p-2 rounded-lg text-slate-400 hover:text-[#0058be] hover:bg-blue-500/5 transition-colors"
                                    aria-label={showPassword ? 'Hide password' : 'Show password'}
                                    onclick={() => (showPassword = !showPassword)}
                                >
                                    <span class="material-symbols-outlined text-xl" aria-hidden="true">
                                        {showPassword ? 'visibility_off' : 'visibility'}
                                    </span>
                                </button>
                            </div>
                        </label>
                    </div>

                    <!-- CTA Button -->
                    <button 
                        type="submit"
                        disabled={loading}
                        class="w-full bg-gradient-to-br from-[#0058be] to-[#2170e4] text-white py-4 rounded-xl font-bold flex items-center justify-center gap-2 shadow-xl shadow-blue-500/20 hover:shadow-2xl hover:shadow-blue-500/30 hover:-translate-y-0.5 active:translate-y-0 active:scale-[0.98] transition-all mt-4 group disabled:opacity-70 disabled:cursor-not-allowed"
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
                    <a class="text-[#0058be] font-bold hover:underline ml-1.5" href="/signup">Sign Up</a>
                </p>
            </div>
        </div>
    </main>

    <!-- Background Decorative Elements -->
    <div class="fixed top-0 left-0 w-full h-full -z-10 pointer-events-none overflow-hidden">
        <div class="absolute top-[-15%] right-[-10%] w-[50%] h-[50%] rounded-full bg-blue-500/5 blur-[140px]"></div>
        <div class="absolute bottom-[-15%] left-[-10%] w-[50%] h-[50%] rounded-full bg-emerald-500/5 blur-[140px]"></div>
    </div>
</div>

<style>
    .fill-1 {
        font-variation-settings: 'FILL' 1;
    }
</style>
