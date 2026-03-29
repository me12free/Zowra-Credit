<script lang="ts">
    import { apiFetch } from '$lib/api';
    import { token } from '$lib/auth';
    import { goto } from '$app/navigation';

    let email = $state('');
    let password = $state('');
    let showPassword = $state(false);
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

<div class="font-body text-brand-neutral min-h-screen flex flex-col bg-white">
    <main class="flex-grow flex items-center justify-center px-6 py-16 md:py-24">
        <div class="w-full max-w-[460px] flex flex-col items-center">
            <div class="mb-14 text-center">
                <div class="mb-8 flex justify-center">
                    <img
                        src="/logo_no_backg.png"
                        alt="Zowra Credits"
                        class="h-[4.75rem] w-auto max-w-[min(100%,22rem)] object-contain object-center sm:h-[5.25rem]"
                        width="352"
                        height="84"
                    />
                </div>
                <h1 class="font-headline text-3xl tracking-tight text-brand-neutral mb-4 font-black">Login</h1>
                <p class="text-brand-neutral/75 font-medium max-w-xs mx-auto leading-relaxed">
                    Access your credit portfolio dashboard
                </p>
            </div>

            <div class="auth-card w-full p-10 md:p-14">
                <form onsubmit={handleLogin} class="space-y-8">
                    {#if error}
                        <div
                            class="rounded-xl border border-red-200 bg-red-50 p-4 text-sm font-medium text-[#dc2626]"
                            role="alert"
                        >
                            {error}
                        </div>
                    {/if}

                    <div class="space-y-2.5">
                        <label class="auth-label ml-1 block" for="login-email">Email Address</label>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >mail</span
                            >
                            <input
                                id="login-email"
                                bind:value={email}
                                required
                                class="auth-input pl-12 pr-4 py-3.5"
                                placeholder="name@company.com"
                                type="email"
                            />
                        </div>
                    </div>

                    <div class="space-y-2.5">
                        <div class="flex items-end justify-between px-1">
                            <label class="auth-label block" for="login-password">Password</label>
                            <a
                                class="text-[11px] font-semibold uppercase tracking-wider text-brand-primary hover:opacity-90"
                                href="/login">Forgot password?</a
                            >
                        </div>
                        <div class="relative group">
                            <span
                                class="material-symbols-outlined pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-brand-neutral/45 transition-colors group-focus-within:text-brand-primary"
                                >lock</span
                            >
                            <input
                                id="login-password"
                                bind:value={password}
                                required
                                class="auth-input py-3.5 pl-12 pr-12"
                                placeholder="••••••••"
                                type={showPassword ? 'text' : 'password'}
                                autocomplete="current-password"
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

                    <button type="submit" disabled={loading} class="auth-btn-primary mt-2">
                        {loading ? 'Logging in...' : 'Login'}
                        <span class="material-symbols-outlined text-xl">arrow_forward</span>
                    </button>
                </form>
            </div>

            <div class="mt-14 text-center">
                <p class="text-sm font-medium text-brand-neutral/85">
                    Don't have an account?
                    <a class="ml-1.5 font-semibold text-brand-primary hover:opacity-90" href="/signup">Sign Up</a>
                </p>
            </div>
        </div>
    </main>
</div>
