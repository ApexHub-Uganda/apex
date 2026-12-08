# Finance module architecture

## Money path

1. Define **fee structures** per class + term.
2. **Bill** class/term → invoices with line items + auto numbers + student balances.
3. **Record payment** (cash/bank/mpesa ref) → approval if required → receipt number → allocate to invoices → sync balance.
4. **Results clearance** reads term `StudentFeeBalance` (paid/billed %).
5. **PDF** receipts/invoices/statements use branded school template.

## Online payments

Gateway adapters exist under `apps/finance/services/gateway/`.
Live provider HTTP is not enabled. Initiate returns HTTP 503 with:

> Payment integrations will be enabled in a future release.

## Security

All endpoints use `RequiresFeature` + `TenantActivePermission` + existing RBAC.
No hardcoded role admin checks.

## Key APIs

| Method | Path | Feature |
|--------|------|---------|
| POST | `/finance/billing/bill-class/` | student_billing |
| POST | `/finance/billing/bill-student/` | student_billing |
| POST | `/finance/payments/` | payment_recording |
| GET | `/finance/payments/{id}/receipt.pdf` | payment_recording |
| GET | `/finance/invoices/{id}/pdf/` | invoice_generation |
| GET | `/finance/statements/{student_id}/pdf/` | parent_fee_statements / billing |
| POST | `/finance/online-payments/` | portal (gateway stub) |

## Balance formula (per term)

```
billed   = sum(invoices for term) - approved discounts
paid     = approved completed payments for term - processed refunds
balance  = billed - paid
```

## Currency handling

Schools have one operating currency, stored on the tenant and shared through the school context. New fee structures and online payment intents inherit that currency. School finance, payroll, hostel, and inventory displays use the tenant currency.

The school currency cannot be changed after monetary records exist. A currency change would otherwise relabel historical balances without converting them; contact support for a controlled migration.

Public landing-page plan prices can be viewed in UGX, USD, KES, RWF, or TZS. Display conversion uses reference rates from Frankfurter v2 through `GET /api/v1/platform/currency-rates/?base=UGX`. It does not change plan prices or checkout currency. The response includes the rate date and a stale flag; rates are cached server-side, and the landing page may use a recent saved response during an outage. If no rate is available, the original plan currency remains visible.

Super-admins can choose a persistent display currency in the admin navbar. Dashboard, analytics, billing, and plan-management amounts are converted for display only; if rates are unavailable, values stay in their source currencies. Platform subscription and payment analytics retain totals grouped by their original currencies and are only combined for display when reference rates are available.

Plan prices keep their configured currency through checkout. The plan editor shows amounts in the selected admin display currency and converts edits back to the plan's configured currency before saving. Changing a plan's currency changes the denomination used for that plan, including for schools subscribed to it; it does not change any school's display preference or operating currency.
