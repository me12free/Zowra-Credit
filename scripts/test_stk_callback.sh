#!/usr/bin/env bash
# POST a minimal successful STK callback (Daraja-shaped JSON; no webhook token required).
# Usage: from project root, with .env loaded or export API_BASE.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ -f .env ]]; then set -a; source .env; set +a; fi
BASE="${API_BASE:-http://127.0.0.1:8000}"
LOAN_ID="${1:-1}"
PHONE="${2:-254700000001}"

HDR=(-H "Content-Type: application/json")

PAYLOAD=$(python3 - <<PY
import json
lid = int("$LOAN_ID")
phone = int("$PHONE")
payload = {
  "Body": {
    "stkCallback": {
      "MerchantRequestID": "test-mr",
      "CheckoutRequestID": "test-co",
      "ResultCode": 0,
      "ResultDesc": "Success",
      "CallbackMetadata": {
        "Item": [
          {"Name": "Amount", "Value": 1},
          {"Name": "MpesaReceiptNumber", "Value": "TEST-REF-STK-CB"},
          {"Name": "PhoneNumber", "Value": phone},
          {"Name": "AccountReference", "Value": f"ZOWRA-{lid}"},
        ]
      }
    }
  }
}
print(json.dumps(payload))
PY
)

echo "POST $BASE/mpesa/stk/callback (loan ZOWRA-$LOAN_ID phone $PHONE)"
curl -s -w "\nHTTP %{http_code}\n" "${HDR[@]}" -X POST "$BASE/mpesa/stk/callback" -d "$PAYLOAD"
echo ""
echo "Then GET loan: curl -s -H \"X-Client-Token: \$CLIENT_API_TOKEN\" \"$BASE/api/v1/loans/$LOAN_ID?phone=$PHONE\""
