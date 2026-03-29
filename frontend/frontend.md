# Zowra Credit Frontend (SvelteKit)

This is the modern SvelteKit-based admin dashboard for the Zowra Credit system, built with Tailwind CSS and designed to match the premium aesthetics of the original prototypes.

**Full stack setup:** [../QUICKSTART.md](../QUICKSTART.md) · **README:** [README.md](README.md)

## Features
- **Admin Authentication**: Secure Signup and Login using JWT.
- **Dashboard**: High-level overview of portfolio performance (Disbursements, Repayments, Outstanding).
- **User Management**: View all registered users and their roles.
- **Loan Tracking**: Monitor the lifecycle of every loan from pending to repaid.
- **Transaction Log**: Real-time view of all M-Pesa payments.
- **Revenue Analytics**: Track platform earnings from signature fees.

## Prerequisites
- Node.js (v18 or higher)
- Backend API running at `http://localhost:8000`

## Getting Started

1. **Navigate to the frontend directory**:
   ```bash
   cd frontend
   ```

2. **Install dependencies**:
   ```bash
   npm install
   ```

3. **Run the development server**:
   ```bash
   npm run dev
   ```
   The dashboard will be available at `http://localhost:5173`.

4. **Build for production**:
   ```bash
   npm run build
   ```

## Integration Details
- The frontend connects to the FastAPI backend via the `src/lib/api.ts` utility.
- Authentication tokens are stored in `localStorage` and managed via a Svelte store in `src/lib/auth.ts`.
- Design tokens and styles are consistent with the `FE/` prototype folder using Tailwind CSS.
