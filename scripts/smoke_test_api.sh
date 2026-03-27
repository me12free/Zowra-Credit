#!/usr/bin/env bash
# Smoke-test Zowra Credit API (localhost). Sources .env from repo root for webhook/admin headers only.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi
# Use API_BASE for HTTP calls (do not reuse BASE_URL from .env — that is your public callback URL for Daraja/AT).
BASE="${API_BASE:-http://127.0.0.1:8000}"
WH="${MPESA_WEBHOOK_TOKEN:-}"
ADM="${ADMIN_API_TOKEN:-}"

pass() { echo "OK   $*"; }
fail() { echo "FAIL $*"; exit 1; }

json_hdr=(-H "Content-Type: application/json")
# CLIENT_API_TOKEN: required for /api/v1/* and stk-push/simulate when set in .env
api_hdr=("${json_hdr[@]}")
if [[ -n "${CLIENT_API_TOKEN:-}" ]]; then
  api_hdr+=(-H "X-Client-Token: $CLIENT_API_TOKEN")
fi
webhook_hdr=()
if [[ -n "$WH" ]]; then
  webhook_hdr=(-H "X-Zowra-Webhook-Token: $WH")
fi
admin_hdr=()
if [[ -n "$ADM" ]]; then
  admin_hdr=(-H "X-Admin-Token: $ADM")
fi

echo "=== GET /health ==="
code=$(curl -s -o /tmp/zowra_health.json -w "%{http_code}" "$BASE/health")
[[ "$code" == "200" ]] || fail "/health expected 200 got $code"
pass "/health"

LENDER="254711111111"
BORROWER="254722222222"
AMOUNT="500"

echo "=== POST /api/v1/loans (create pending loan) ==="
code=$(curl -s -o /tmp/zowra_create.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/api/v1/loans" \
  -d "{\"lender_phone\":\"$LENDER\",\"borrower_phone\":\"$BORROWER\",\"amount\":$AMOUNT}")
[[ "$code" == "200" ]] || fail "create loan $code $(cat /tmp/zowra_create.json)"
LOAN_ID=$(python3 -c "import json; print(json.load(open('/tmp/zowra_create.json'))['loan_id'])")
pass "create loan loan_id=$LOAN_ID"

echo "=== GET /api/v1/loans/grouped & repayable ==="
curl -s -o /tmp/zowra_grp.json "${api_hdr[@]}" "$BASE/api/v1/loans/grouped?phone=$BORROWER"
curl -s -o /tmp/zowra_repable.json "${api_hdr[@]}" "$BASE/api/v1/loans/repayable?phone=$BORROWER"
pass "grouped + repayable"

echo "=== POST /mpesa/simulate (signature) ==="
code=$(curl -s -o /tmp/zowra_sig.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/mpesa/simulate" \
  -d "{\"phone\":\"$BORROWER\",\"amount\":1,\"action\":\"signature\",\"loan_id\":$LOAN_ID,\"ref\":\"SMOKE-SIG-${RANDOM}\"}")
[[ "$code" == "200" ]] || fail "simulate signature $code $(cat /tmp/zowra_sig.json)"
pass "simulate signature"

echo "=== GET /api/v1/loans & dashboard ==="
curl -s -o /tmp/zowra_loans_b.json "${api_hdr[@]}" "$BASE/api/v1/loans?phone=$BORROWER"
curl -s -o /tmp/zowra_dash.json "${api_hdr[@]}" "$BASE/api/v1/dashboard/summary?phone=$BORROWER"
pass "loans + dashboard (borrower)"

echo "=== GET /api/v1/loans/{id} & ledger ==="
code=$(curl -s -o /tmp/zowra_loan_one.json -w "%{http_code}" "${api_hdr[@]}" "$BASE/api/v1/loans/$LOAN_ID?phone=$BORROWER")
[[ "$code" == "200" ]] || fail "get loan $code"
code=$(curl -s -o /tmp/zowra_ledger.json -w "%{http_code}" "${api_hdr[@]}" "$BASE/api/v1/loans/$LOAN_ID/ledger?phone=$BORROWER")
[[ "$code" == "200" ]] || fail "ledger $code"
pass "loan detail + ledger"

echo "=== POST /mpesa/simulate (repayment — partial) ==="
code=$(curl -s -o /tmp/zowra_rep.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/mpesa/simulate" \
  -d "{\"phone\":\"$BORROWER\",\"amount\":200,\"action\":\"repayment\",\"loan_id\":$LOAN_ID,\"ref\":\"SMOKE-REP-001\"}")
[[ "$code" == "200" ]] || fail "simulate repayment $code $(cat /tmp/zowra_rep.json)"
pass "simulate repayment"

echo "=== POST /api/v1/loans/{id}/repay (API repay) ==="
code=$(curl -s -o /tmp/zowra_api_rep.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/api/v1/loans/$LOAN_ID/repay" \
  -d "{\"phone\":\"$BORROWER\",\"amount\":300,\"ref\":\"SMOKE-API-REP-001\"}")
[[ "$code" == "200" ]] || fail "api repay $code $(cat /tmp/zowra_api_rep.json)"
pass "api repay (should complete loan if balance was 300 after partial)"

echo "=== POST /ussd (form) ==="
code=$(curl -s -o /tmp/zowra_ussd.txt -w "%{http_code}" -X POST "$BASE/ussd" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "sessionId=sess-smoke" \
  --data-urlencode "serviceCode=*384*99#" \
  --data-urlencode "phoneNumber=$LENDER" \
  --data-urlencode "text=")
[[ "$code" == "200" ]] || fail "ussd $code"
pass "ussd callback (plain text)"

echo "=== POST /mpesa/webhook (simple JSON) ==="
# Second loan for webhook test: new pending loan then confirm via webhook
code=$(curl -s -o /tmp/zowra_w_loan.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/api/v1/loans" \
  -d "{\"lender_phone\":\"$LENDER\",\"borrower_phone\":\"254733333333\",\"amount\":100}")
[[ "$code" == "200" ]] || fail "webhook prep loan $code"
WLOAN=$(python3 -c "import json; print(json.load(open('/tmp/zowra_w_loan.json'))['loan_id'])")
code=$(curl -s -o /tmp/zowra_webhook.json -w "%{http_code}" "${json_hdr[@]}" "${webhook_hdr[@]}" -X POST "$BASE/mpesa/webhook" \
  -d "{\"phone\":\"254733333333\",\"amount\":1,\"ref\":\"WH-${RANDOM}\",\"account_ref\":\"ZOWRA-${WLOAN}\"}")
[[ "$code" == "200" ]] || fail "webhook $code $(cat /tmp/zowra_webhook.json) — set MPESA_WEBHOOK_TOKEN in .env and re-run if 401"
pass "mpesa webhook"

echo "=== POST /mpesa/c2b/validation & /confirmation ==="
code=$(curl -s -o /tmp/zowra_c2bv.json -w "%{http_code}" "${json_hdr[@]}" "${webhook_hdr[@]}" -X POST "$BASE/mpesa/c2b/validation" \
  -d "{\"BillRefNumber\":\"LOAN-$WLOAN\",\"TransAmount\":\"50\",\"MSISDN\":\"254733333333\",\"TransID\":\"C2BV-${RANDOM}\"}")
[[ "$code" == "200" ]] || fail "c2b validation $code"
code=$(curl -s -o /tmp/zowra_c2bc.json -w "%{http_code}" "${json_hdr[@]}" "${webhook_hdr[@]}" -X POST "$BASE/mpesa/c2b/confirmation" \
  -d "{\"BillRefNumber\":\"LOAN-$WLOAN\",\"TransAmount\":\"50\",\"MSISDN\":\"254733333333\",\"TransID\":\"C2BC-${RANDOM}\"}")
[[ "$code" == "200" ]] || fail "c2b confirmation $code"
pass "c2b validation + confirmation"

echo "=== POST /mpesa/stk/callback (minimal success shape) ==="
# Need a fresh loan for stk path or use repayment on existing — use another borrower
code=$(curl -s -o /tmp/zowra_stk_loan.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/api/v1/loans" \
  -d "{\"lender_phone\":\"$LENDER\",\"borrower_phone\":\"254744444444\",\"amount\":200}")
[[ "$code" == "200" ]] || fail "stk prep loan $code"
STK_LOAN=$(python3 -c "import json; print(json.load(open('/tmp/zowra_stk_loan.json'))['loan_id'])")
STK_PAYLOAD=$(python3 - <<PY
import json
lid = int("$STK_LOAN")
payload = {
  "Body": {
    "stkCallback": {
      "MerchantRequestID": "mr",
      "CheckoutRequestID": "co",
      "ResultCode": 0,
      "ResultDesc": "Success",
      "CallbackMetadata": {
        "Item": [
          {"Name": "Amount", "Value": 1},
          {"Name": "MpesaReceiptNumber", "Value": "STK-REF-SMOKE"},
          {"Name": "PhoneNumber", "Value": 254744444444},
          {"Name": "AccountReference", "Value": f"ZOWRA-{lid}"},
        ]
      }
    }
  }
}
print(json.dumps(payload))
PY
)
code=$(curl -s -o /tmp/zowra_stkcb.json -w "%{http_code}" "${json_hdr[@]}" "${webhook_hdr[@]}" -X POST "$BASE/mpesa/stk/callback" -d "$STK_PAYLOAD")
[[ "$code" == "200" ]] || fail "stk callback $code $(cat /tmp/zowra_stkcb.json)"
pass "stk callback (signature for pending loan)"

echo "=== POST /mpesa/stk-push (may fail without real Daraja sandbox) ==="
code=$(curl -s -o /tmp/zowra_stkpush.json -w "%{http_code}" "${api_hdr[@]}" -X POST "$BASE/mpesa/stk-push" \
  -d "{\"phone\":\"254755555555\",\"amount\":1,\"loan_id\":$STK_LOAN,\"transaction_desc\":\"smoke\"}")
if [[ "$code" == "200" ]]; then
  pass "stk-push (Daraja accepted)"
else
  echo "SKIP stk-push: HTTP $code (expected if credentials/sandbox not valid) — response: $(head -c 200 /tmp/zowra_stkpush.json)..."
fi

echo "=== GET /admin/* ==="
if [[ -n "$ADM" ]]; then
  code=$(curl -s -o /tmp/zowra_adm_s.json -w "%{http_code}" "${admin_hdr[@]}" "$BASE/admin/summary")
  [[ "$code" == "200" ]] || fail "admin summary $code"
  code=$(curl -s -o /tmp/zowra_adm_u.json -w "%{http_code}" "${admin_hdr[@]}" "$BASE/admin/users?limit=5")
  [[ "$code" == "200" ]] || fail "admin users $code"
  code=$(curl -s -o /tmp/zowra_adm_l.json -w "%{http_code}" "${admin_hdr[@]}" "$BASE/admin/loans?limit=5")
  [[ "$code" == "200" ]] || fail "admin loans $code"
  pass "admin endpoints"
else
  echo "SKIP admin: ADMIN_API_TOKEN not set in environment"
fi

echo ""
echo "=== All automated checks passed ==="
echo "Sample outputs: /tmp/zowra_*.json"
