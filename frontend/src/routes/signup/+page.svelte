<script lang="ts">
    import { apiFetch } from '$lib/api';
    import { token } from '$lib/auth';
    import { goto } from '$app/navigation';
    import { toast } from '$lib/toast';
    import { getUserMessage } from '$lib/userMessage';

    let fullName = $state('');
    let email = $state('');
    let phone = $state('');
    let password = $state('');
    let confirmPassword = $state('');
    let showPassword = $state(false);
    let showConfirmPassword = $state(false);
    let loading = $state(false);

    async function handleSignup(e: SubmitEvent) {
        e.preventDefault();
        if (password !== confirmPassword) {
            toast.error('Passwords do not match.');
            return;
        }
        if (password.length < 8) {
            toast.error('Password must be at least 8 characters.');
            return;
        }
        loading = true;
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
            toast.success("Account created — you're signed in.");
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
                    <label class="block space-y-1.5">
                        <span class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Full Name</span>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors" aria-hidden="true">person</span>
                            <input 
                                id="signup-fullname"
                                name="full_name"
                                autocomplete="name"
                                bind:value={fullName}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="Enter your full name" 
                                type="text"
                            />
                        </div>
                    </label>

                    <label class="block space-y-1.5">
                        <span class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Email Address</span>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors" aria-hidden="true">mail</span>
                            <input 
                                id="signup-email"
                                name="email"
                                autocomplete="email"
                                bind:value={email}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="name@company.com" 
                                type="email"
                            />
                        </div>
                    </label>

                    <label class="block space-y-1.5">
                        <span class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Phone Number</span>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors" aria-hidden="true">phone</span>
                            <input 
                                id="signup-phone"
                                name="phone"
                                autocomplete="tel"
                                bind:value={phone}
                                required
                                class="w-full pl-12 pr-4 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="254700000000" 
                                type="text"
                            />
                        </div>
                    </label>

                    <label class="block space-y-1.5">
                        <span class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Password</span>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors pointer-events-none" aria-hidden="true">lock</span>
                            <input 
                                id="signup-password"
                                name="password"
                                autocomplete="new-password"
                                bind:value={password}
                                minlength="8"
                                maxlength="128"
                                required
                                class="w-full pl-12 pr-12 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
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

                    <label class="block space-y-1.5">
                        <span class="block text-[11px] font-bold tracking-widest uppercase ml-1 text-slate-700">Confirm Password</span>
                        <div class="relative group">
                            <span class="material-symbols-outlined absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 group-focus-within:text-[#0058be] transition-colors pointer-events-none" aria-hidden="true">shield</span>
                            <input 
                                id="signup-password-confirm"
                                name="confirm_password"
                                autocomplete="new-password"
                                bind:value={confirmPassword}
                                minlength="8"
                                maxlength="128"
                                required
                                class="w-full pl-12 pr-12 py-3.5 bg-white border border-slate-200 rounded-xl focus:ring-2 focus:ring-blue-500/10 focus:border-blue-500/40 text-slate-900 transition-all font-medium placeholder:text-slate-500" 
                                placeholder="••••••••" 
                                type={showConfirmPassword ? 'text' : 'password'}
                            />
                            <button
                                type="button"
                                class="absolute right-2 top-1/2 -translate-y-1/2 p-2 rounded-lg text-slate-400 hover:text-[#0058be] hover:bg-blue-500/5 transition-colors"
                                aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                                onclick={() => (showConfirmPassword = !showConfirmPassword)}
                            >
                                <span class="material-symbols-outlined text-xl" aria-hidden="true">
                                    {showConfirmPassword ? 'visibility_off' : 'visibility'}
                                </span>
                            </button>
                        </div>
                    </label>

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
