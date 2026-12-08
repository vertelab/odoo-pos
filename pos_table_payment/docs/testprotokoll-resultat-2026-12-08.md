# Testprotokoll — resultat

**Moduler:** `pos_table_payment` 18.0.1.0.0 + `pos_table_payment_cashregister` 18.0.1.0.0  
**Testdatum:** 2026-12-08  
**Odoo:** 18.0-20260701  
**Databas:** `tp_res` — skapad för ändamålet, droppad efter körningen  
**Kommando:**

```bash
checkmodule -d tp_res \
    -m pos_table_payment,pos_table_payment_cashregister,pos_cashregister_se \
    -D -t --test-tags /pos_table_payment,/pos_table_payment_cashregister,/pos_cashregister_se \
    -l test
```

Returkod `0`. Odoo:s egen sammanfattning: `0 failed, 0 error(s) of 158 tests`
(54 i de två table payment-modulerna, resten i `pos_cashregister_se`).

> **Kompletterat 2026-12-08 (task 5.5).** Sviten var 51 tester när
> ändringen skrevs. Task 5.5 lade till `test_tip_in_z_report.py` (3 tester),
> och `pos_cashregister_se` togs med i körningen för att bevisa att
> bryggans override av `_collect_figures` inte bryter kassaregistrets egna
> Z- och X-tester.

---

## 1. Sammanfattning per testfil

| Testfil | Testklass | Antal | Resultat |
|---|---|---|---|
| `pos_table_payment/tests/test_registration_device.py` | `TestRegistrationDevice` | 9 | Godkänd |
| `pos_table_payment/tests/test_tips.py` | `TestTips` | 7 | Godkänd |
| `pos_table_payment/tests/test_card_payment.py` | `TestCardPayment` | 9 | Godkänd |
| `pos_table_payment/tests/test_receipt.py` | `TestTablePaymentReceipt` | 8 | Godkänd |
| `pos_table_payment_cashregister/tests/test_control_code.py` | `TestControlCode` | 10 | Godkänd |
| `pos_table_payment_cashregister/tests/test_offline_and_interruption.py` | `TestOfflineAndInterruption` | 8 | Godkänd |
| `pos_table_payment_cashregister/tests/test_tip_in_z_report.py` | `TestTipInZReport` | 3 | Godkänd |
| **Summa (table payment)** | | **54** | **54 godkända, 0 underkända** |
| `pos_cashregister_se/tests/` (regression) | 7 klasser | 104 | Godkänd |
| **Summa (hela körningen)** | | **158** | **158 godkända, 0 underkända** |

---

## 2. Samtliga testmetoder

Varje rad kördes i denna svit och passerade.

### `pos_table_payment/tests/test_registration_device.py`

- `TestRegistrationDevice.test_archived_device_still_holds_its_hardware_id` — Godkänd
- `TestRegistrationDevice.test_duplicate_hardware_id_is_refused` — Godkänd
- `TestRegistrationDevice.test_link_is_saved_on_the_device` — Godkänd
- `TestRegistrationDevice.test_one_sequence_per_restaurant` — Godkänd
- `TestRegistrationDevice.test_phone_registered_as_terminal` — Godkänd
- `TestRegistrationDevice.test_phone_without_link_is_refused` — Godkänd
- `TestRegistrationDevice.test_registration_unit_type_is_explicit` — Godkänd
- `TestRegistrationDevice.test_session_refused_for_unknown_device` — Godkänd
- `TestRegistrationDevice.test_two_terminals_share_a_sequence` — Godkänd

### `pos_table_payment/tests/test_tips.py`

- `TestTips.test_no_tip` — Godkänd
- `TestTips.test_preset_percentages` — Godkänd
- `TestTips.test_tip_does_not_affect_vat` — Godkänd
- `TestTips.test_tip_is_booked_without_vat` — Godkänd
- `TestTips.test_tip_line_refuses_vat_liable_product` — Godkänd
- `TestTips.test_tip_on_split_bill_is_per_payment` — Godkänd
- `TestTips.test_tip_selected_and_captured` — Godkänd

### `pos_table_payment/tests/test_card_payment.py`

- `TestCardPayment.test_card_payment_succeeds` — Godkänd
- `TestCardPayment.test_connection_token_is_fetched_from_backend` — Godkänd
- `TestCardPayment.test_declined_card_leaves_no_capture` — Godkänd
- `TestCardPayment.test_intent_is_created_for_sek_with_card_present` — Godkänd
- `TestCardPayment.test_missing_connection_token_is_an_error` — Godkänd
- `TestCardPayment.test_no_transport_raises` — Godkänd
- `TestCardPayment.test_non_sek_order_is_refused` — Godkänd
- `TestCardPayment.test_payment_linked_to_table_order` — Godkänd
- `TestCardPayment.test_split_bill_creates_one_payment_per_guest` — Godkänd

### `pos_table_payment/tests/test_receipt.py`

- `TestTablePaymentReceipt.test_control_code_required_before_registering` — Godkänd
- `TestTablePaymentReceipt.test_digital_receipt_carries_same_fields` — Godkänd
- `TestTablePaymentReceipt.test_no_tip_line_when_no_tip` — Godkänd
- `TestTablePaymentReceipt.test_payload_code_matches_payment_code` — Godkänd
- `TestTablePaymentReceipt.test_receipt_separates_the_tip` — Godkänd
- `TestTablePaymentReceipt.test_receipt_shows_control_code` — Godkänd
- `TestTablePaymentReceipt.test_receipt_states_cash` — Godkänd
- `TestTablePaymentReceipt.test_receipt_states_tap_to_pay` — Godkänd

### `pos_table_payment_cashregister/tests/test_control_code.py`

- `TestControlCode.test_code_cannot_be_replaced` — Godkänd
- `TestControlCode.test_control_code_from_control_system` — Godkänd
- `TestControlCode.test_control_code_from_control_unit` — Godkänd
- `TestControlCode.test_control_code_in_journal_payload` — Godkänd
- `TestControlCode.test_control_code_stored_on_payment` — Godkänd
- `TestControlCode.test_fabricated_code_is_refused` — Godkänd
- `TestControlCode.test_no_driver_raises` — Godkänd
- `TestControlCode.test_receipt_data_carries_what_the_unit_needs` — Godkänd
- `TestControlCode.test_registration_without_code_is_refused` — Godkänd
- `TestControlCode.test_unreachable_unit_leaves_payment_pending` — Godkänd

### `pos_table_payment_cashregister/tests/test_offline_and_interruption.py`

- `TestOfflineAndInterruption.test_control_unit_comes_back` — Godkänd
- `TestOfflineAndInterruption.test_manual_queue_lists_pending_orders` — Godkänd
- `TestOfflineAndInterruption.test_no_registration_in_pending_state` — Godkänd
- `TestOfflineAndInterruption.test_pending_when_control_unit_does_not_respond` — Godkänd
- `TestOfflineAndInterruption.test_registering_the_order_marks_payments` — Godkänd
- `TestOfflineAndInterruption.test_repeated_attempts_keep_payment_pending` — Godkänd
- `TestOfflineAndInterruption.test_retry_counter_increments` — Godkänd
- `TestOfflineAndInterruption.test_warning_flag_before_card_read` — Godkänd

### `pos_table_payment_cashregister/tests/test_tip_in_z_report.py`

- `TestTipInZReport.test_pending_tip_is_not_in_the_z_report` — Godkänd
- `TestTipInZReport.test_tip_does_not_move_vat_fields` — Godkänd
- `TestTipInZReport.test_tip_is_its_own_row_in_z_report` — Godkänd

---

## 3. Vad testerna INTE bevisar

Stripe mockas på transportgränsen (`_stripe_request`). Mocken prövar flödet,
inte integrationen. Att payloaden accepteras av Stripes riktiga API, att
Tap to Pay fungerar på en fysisk enhet och att kontrollenhetens protokoll
stämmer är **inte** verifierat här — se `docs/blockerare.md`.

Kontrollkodskontraktet testas med en mockad drivrutin. Ingen riktig
kontrollenhet eller kontrollsystem har anropats.

