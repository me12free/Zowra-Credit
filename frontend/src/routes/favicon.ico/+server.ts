import { redirect } from '@sveltejs/kit';

/** Browsers request `/favicon.ico` by default; we serve SVG at `/favicon.svg`. */
export function GET() {
	redirect(302, '/favicon.svg');
}
