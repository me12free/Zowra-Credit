<script lang="ts">
    import { apiFetch } from '$lib/api';
    import { token } from '$lib/auth';
    import { goto } from '$app/navigation';

    let fullName = $state('');
    let email = $state('');
    let phone = $state('');
    let password = $state('');
    let confirmPassword = $state('');
    let showPassword = $state(false);
    let showConfirmPassword = $state(false);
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

<div class="font-body text-brand-neutral min-h-screen flex flex-col bg-white">
    <main class="flex-grow flex items-center justify-center px-6 py-14 md:py-20">
        <div class="w-full max-w-[440px] flex flex-col items-center">
            <div class="mb-12 text-center">
                <div class="mb-8 flex justify-center">
                    <img
                        src="/logo_no_backg.png"
                        alt="Zowra Credits"
                        class="h-[4.75rem] w-auto max-w-[min(100%,22rem)] object-contain object-center sm:h-[5.25rem]"
                        width="352"
                        height="84"
                    />
                </div>
                <h1 class="font-headline text-3xl tracking-tight text-brand-neutral mb-3 font-black">Create Account</h1>
                <p class="text-brand-neutral/75 font-medium leading-relaxed">Join the next generation of credit management</p>
            </div>

            <div class="auth-card w-full p-10 md:p-12">
                <form onsubmit={handleSignup} class="space-y-6">
                    {#if error}
                        <div
                            class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm font-medium text-[#dc2626]"
                            role="alert"
                        >
                            {error}
                        </div>
                    {/if}

                    <div class="space-y-2">
                        <label class="auth-label ml-1 block" for="signup-name">Full Name</label>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >person</span
                            >
                            <input
                                id="signup-name"
                                bind:value={fullName}
                                required
                                class="auth-input pl-12 pr-4 py-3.5"
                                placeholder="Enter your full name"
                                type="text"
                            />
                        </div>
                    </div>

                    <div class="space-y-2">
                        <label class="auth-label ml-1 block" for="signup-email">Email Address</label>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >mail</span
                            >
                            <input
                                id="signup-email"
                                bind:value={email}
                                required
                                class="auth-input pl-12 pr-4 py-3.5"
                                placeholder="name@company.com"
                                type="email"
                            />
                        </div>
                    </div>

                    <div class="space-y-2">
                        <label class="auth-label ml-1 block" for="signup-phone">Phone Number</label>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >phone</span
                            >
                            <input
                                id="signup-phone"
                                bind:value={phone}
                                required
                                class="auth-input pl-12 pr-4 py-3.5"
                                placeholder="254700000000"
                                type="text"
                            />
                        </div>
                    </div>

                    <div class="space-y-2">
                        <label class="auth-label ml-1 block" for="signup-password">Password</label>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >lock</span
                            >
                            <input
                                id="signup-password"
                                bind:value={password}
                                required
                                class="auth-input py-3.5 pl-12 pr-12"
                                placeholder="••••••••"
                                type={showPassword ? 'text' : 'password'}
                                autocomplete="new-password"
                            />
                            <button
                                type="button"
                                class="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-brand-neutral/50 transition-colors hover:bg-brand-primary-10 hover:text-brand-primary"
                                aria-label={showPassword ? 'Hide password' : 'Show password'}
                                aria-pressed={showPassword}
                                onclick={() => (showPassword = !showPassword)}
                            >
                                <span class="material-symbols-outlined text-[22px] leading-none">
                                    {showPassword ? 'visibility_off' : 'visibility'}
                                </span>
                            </button>
                        </div>
                    </div>

                    <div class="space-y-2">
                        <label class="auth-label ml-1 block" for="signup-confirm">Confirm Password</label>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >shield</span
                            >
                            <input
                                id="signup-confirm"
                                bind:value={confirmPassword}
                                required
                                class="auth-input py-3.5 pl-12 pr-12"
                                placeholder="••••••••"
                                type={showConfirmPassword ? 'text' : 'password'}
                                autocomplete="new-password"
                            />
                            <button
                                type="button"
                                class="absolute right-3 top-1/2 -translate-y-1/2 rounded-md p-1 text-brand-neutral/50 transition-colors hover:bg-brand-primary-10 hover:text-brand-primary"
                                aria-label={showConfirmPassword ? 'Hide confirm password' : 'Show confirm password'}
                                aria-pressed={showConfirmPassword}
                                onclick={() => (showConfirmPassword = !showConfirmPassword)}
                            >
                                <span class="material-symbols-outlined text-[22px] leading-none">
                                    {showConfirmPassword ? 'visibility_off' : 'visibility'}
                                </span>
                            </button>
                        </div>
                    </div>

                    <button type="submit" disabled={loading} class="auth-btn-primary mt-2">
                        {loading ? 'Creating Account...' : 'Sign Up'}
                        <span class="material-symbols-outlined text-xl">arrow_forward</span>
                    </button>
                </form>
            </div>

            <div class="mt-12 text-center">
                <p class="font-medium text-brand-neutral/85">
                    Already have an account?
                    <a class="ml-1 font-semibold text-brand-primary hover:opacity-90" href="/login">Sign In</a>
                </p>
            </div>
        </div>
    </main>
</div>
