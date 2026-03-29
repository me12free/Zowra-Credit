# Screenshots for README or presentations

USSD captures live in **`frontend/assets/`** (PNG). Link them from the root [**README.md**](../../README.md) **Screenshots** section using paths like `frontend/assets/01-ussd-main.png`.

## Current assets (`frontend/assets/`)

| File | What it shows |
|------|----------------|
| `01-ussd-main.png` | Main menu: Zowra Credit Menu — Give a Loan, My Loans, Repay, Loan Requests, Exit |
| `02-ussd-requests.png` | Loan Requests / pending offer flow (borrower) |
| `03-ussd-my-loans.png` | My Loans — Loans I Gave / Loans I Owe |
| `04-ussd-repay.png` | Repay a Loan — select loan, full / partial |

## Preview

Paths are relative to this file (`docs/screenshots/`).

### 1 — Main menu

![Zowra Credit Menu — USSD main](../../frontend/assets/01-ussd-main.png)

### 2 — Loan Requests

![Loan Requests / pending offers](../../frontend/assets/02-ussd-requests.png)

### 3 — My Loans

![My Loans — Loans I Gave / Owe](../../frontend/assets/03-ussd-my-loans.png)

### 4 — Repay

![Repay a Loan](../../frontend/assets/04-ussd-repay.png)

## Dashboard (add later)

| File | What to capture |
|------|-----------------|
| `05-web-dashboard.png` | SvelteKit dashboard after login (KPIs / admin) — add when ready |

You can keep the file in **`frontend/assets/`** next to the USSD shots, or place it under **`docs/screenshots/`** if you prefer a single folder for README-only images.

## Tips

- Use **sandbox** phones registered in Africa’s Talking / Daraja.
- Redact or mask **real MSISDNs** if required by privacy policy.
- Keep file size reasonable (< 500 KB each) for GitHub rendering.

Example for **README.md** at repo root (same images):

```markdown
![USSD main menu](frontend/assets/01-ussd-main.png)
```
