<script lang="ts">
    import { apiFetch } from '$lib/api';
    import { token } from '$lib/auth';
    import { goto } from '$app/navigation';

    let fullName = $state('');
    let email = $state('');
    let phone = $state('');
    let password = $state('');
    let confirmPassword = $state('');
    let error = $state('');
    let loading = $state(false);

    async function handleSignup(e: SubmitEvent) {
        e.preventDefault();
        if (password !== confirmPassword) {
            error = 'Passwords do not match';
            return;
        }
        loading = true;
        error = '';
        try {
            const data = await apiFetch('/auth/signup', {
                method: 'POST',
                body: JSON.stringify({ 
                    full_name: fullName, 
                    email, 
                    phone,
                    password 
                })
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

<div class="font-body text-slate-900 min-h-screen flex flex-col bg-slate-50">
    <main class="flex-grow flex items-center justify-center px-6 py-12 md:py-20">
        <div class="w-full max-w-[440px] flex flex-col items-center">
            <!-- Branding Header -->
            <div class="mb-10 text-center">
                <div class="inline-flex items-center gap-2 mb-6">
                    <div class="w-10 h-10 bg-gradient-to-br from-[#0058be] to-[#2170e4] rounded-xl flex items-center justify-center shadow-lg shadow-blue-500/20">
                        <span class="material-symbols-outlined text-white fill-1">account_balance_wallet</span>
                    </div>
                    <span class="font-headline text-2xl font-extrabold tracking-tight text-[#111c2d]">Zowra Credits</span>
                </div>
                <h1 class="font-headline text-3xl tracking-tight text-slate-900 mb-2 font-black">Create Account</h1>
                <p class="text-slate-500 font-medium">Join the next generation of credit management</p>
            </div>

            <!-- Signup Form -->
            <div class="w-full bg-white rounded-2xl p-8 shadow-[0_8px_30px_rgb(0,0,0,0.04)] border border-slate-100">
                <form onsubmit={handleSignup} class="space-y-5">
                    {#if error}
                        <div class="bg-red-50 text-red-600 p-4 rounded-xl text-sm font-medium border border-red-100">
                            {error}
                        </div>
                    {/if}

                    <div class="space-y-1.5">
                        <label class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Full Name</label>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors">person</span>
                            <input 
                                bind:value={fullName}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="Enter your full name" 
                                type="text"
                            />
                        </div>
                    </div>

                    <div class="space-y-1.5">
                        <label class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Email Address</label>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors">mail</span>
                            <input 
                                bind:value={email}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="name@company.com" 
                                type="email"
                            />
                        </div>
                    </div>

                    <div class="space-y-1.5">
                        <label class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Phone Number</label>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors">phone</span>
                            <input 
                                bind:value={phone}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="254700000000" 
                                type="text"
                            />
                        </div>
                    </div>

                    <div class="space-y-1.5">
                        <label class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Password</label>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors">lock</span>
                            <input 
                                bind:value={password}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="••••••••" 
                                type="password"
                            />
                        </div>
                    </div>

                    <div class="space-y-1.5">
                        <label class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Confirm Password</label>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors">shield</span>
                            <input 
                                bind:value={confirmPassword}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="••••••••" 
                                type="password"
                            />
                        </div>
                    </div>

                    <button 
                        type="submit"
                        disabled={loading}
                        class="w-full bg-gradient-to-br from-[#0058be] to-[#2170e4] text-white py-4 rounded-xl font-bold flex items-center justify-center gap-2 shadow-lg shadow-blue-500/20 hover:shadow-xl hover:shadow-blue-500/30 active:scale-[0.98] transition-all mt-4 group disabled:opacity-70 disabled:cursor-not-allowed"
                    >
                        {loading ? 'Creating Account...' : 'Sign Up'}
                        <span class="material-symbols-outlined text-xl group-hover:translate-x-1 transition-transform">arrow_forward</span>
                    </button>
                </form>
            </div>

            <div class="mt-10 text-center space-y-4">
                <p class="font-medium text-slate-600">
                    Already have an account? 
                    <a class="text-[#0058be] font-bold hover:underline ml-1" href="/login">Sign In</a>
                </p>
            </div>
        </div>
    </main>
</div>
