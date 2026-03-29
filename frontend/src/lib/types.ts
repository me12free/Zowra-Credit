/** Shapes returned by admin list endpoints (subset used by the dashboard). */

export type AdminUser = {
    id: number;
    phone: string;
    role: string;
    created_at: string;
};

export type AdminLoan = {
    id: number;
    borrower_phone: string;
    amount: number;
    balance: number;
    status: string;
    maturity_date: string | null;
};

export type AdminPayment = {
    mpesa_ref: string;
    payer_phone: string;
    amount: number;
    payment_type: string;
    created_at: string;
};
