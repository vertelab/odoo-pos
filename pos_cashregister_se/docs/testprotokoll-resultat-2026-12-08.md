# Testprotokoll — resultat

**Modul:** `pos_cashregister_se` 18.0.1.6.0 + `pos_cashregister_se_blackbox` 18.0.1.0.0  
**Testdatum:** 2026-12-08  
**Odoo:** 18.0-20260701  
**Databas:** `csr_result` — skapad för ändamålet, droppad efter körningen  
**Kommando:**

```bash
checkmodule -d csr_result \
    -m pos_cashregister_se,pos_cashregister_se_blackbox \
    -D -t --test-tags /pos_cashregister_se,/pos_cashregister_se_blackbox \
    -l test
```

Returkod `0`. Odoo:s egen sammanfattning: `0 failed, 0 error(s) of 115 tests`.

---

## 1. Sammanfattning per testfil

| Testfil | Testklass | Antal | Resultat |
|---|---|---|---|
| `tests/test_daily_reports.py` | `TestDagrapporter` | 19 | Godkänd |
| `tests/test_journal_entry.py` | `TestJournalEntry` | 9 | Godkänd |
| `tests/test_journal_memory_events.py` | `TestJournalminneHandelser` | 14 | Godkänd |
| `tests/test_prohibited_functions.py` | `TestOtillatnaFunktioner` | 14 | Godkänd |
| `tests/test_receipt_output.py` | `TestKvittoutskrift` | 19 | Godkänd |
| `tests/test_registration_unit.py` | `TestRegistrationUnit` | 7 | Godkänd |
| `tests/test_xml_export.py` | `TestXmlExport` | 22 | Godkänd |
| `pos_cashregister_se_blackbox/tests/test_blackbox.py` | `TestBlackbox` | 11 | Godkänd |
| **Summa** | | **115** | **115 godkända, 0 underkända** |

---

## 2. Samtliga testmetoder

Varje rad är en metod som kördes i denna svit och som passerade.

### `tests/test_daily_reports.py`

- `TestDagrapporter.test_drawer_openings_counted` — Godkänd
- `TestDagrapporter.test_no_z_report_for_unused_unit` — Godkänd
- `TestDagrapporter.test_return_in_payment_breakdown_not_in_receipt_count` — Godkänd
- `TestDagrapporter.test_swedish_time_under_dst` — Godkänd
- `TestDagrapporter.test_swedish_time_winter` — Godkänd
- `TestDagrapporter.test_tax_breakdown_ignores_returns` — Godkänd
- `TestDagrapporter.test_x_report_consumes_no_z_sequence` — Godkänd
- `TestDagrapporter.test_x_report_does_not_close_session` — Godkänd
- `TestDagrapporter.test_x_report_has_same_figures_as_z` — Godkänd
- `TestDagrapporter.test_x_report_logged_in_journal` — Godkänd
- `TestDagrapporter.test_z_report_cannot_be_deleted` — Godkänd
- `TestDagrapporter.test_z_report_cannot_be_modified` — Godkänd
- `TestDagrapporter.test_z_report_created_on_session_close` — Godkänd
- `TestDagrapporter.test_z_report_is_retrievable_without_recreation` — Godkänd
- `TestDagrapporter.test_z_report_logged_in_journal` — Godkänd
- `TestDagrapporter.test_z_report_mandatory_fields` — Godkänd
- `TestDagrapporter.test_z_sequence_is_unbroken` — Godkänd
- `TestDagrapporter.test_z_sequence_separate_from_journal_sequence` — Godkänd
- `TestDagrapporter.test_zero_sales_day_reports_zero_receipts` — Godkänd

### `tests/test_journal_entry.py`

- `TestJournalEntry.test_amount_and_payload_stored` — Godkänd
- `TestJournalEntry.test_db_guard_revokes_write_privileges` — Godkänd
- `TestJournalEntry.test_t3_deleted_article_stays_in_journal` — Godkänd
- `TestJournalEntry.test_t3_sequence_is_unbroken` — Godkänd
- `TestJournalEntry.test_t4_orm_unlink_blocked` — Godkänd
- `TestJournalEntry.test_t4_orm_write_blocked` — Godkänd
- `TestJournalEntry.test_t5_chain_detects_tampering` — Godkänd
- `TestJournalEntry.test_t5_chain_intact` — Godkänd
- `TestJournalEntry.test_unknown_event_type_rejected` — Godkänd

### `tests/test_journal_memory_events.py`

- `TestJournalminneHandelser.test_cash_float_change_is_logged` — Godkänd
- `TestJournalminneHandelser.test_cash_float_change_uses_counted_opening_float` — Godkänd
- `TestJournalminneHandelser.test_chain_remains_valid_after_new_events` — Godkänd
- `TestJournalminneHandelser.test_change_parked_is_logged` — Godkänd
- `TestJournalminneHandelser.test_clear_is_logged` — Godkänd
- `TestJournalminneHandelser.test_clock_adjustment_is_logged` — Godkänd
- `TestJournalminneHandelser.test_delete_parked_is_logged` — Godkänd
- `TestJournalminneHandelser.test_drawer_opening_without_sale_is_logged` — Godkänd
- `TestJournalminneHandelser.test_drawer_openings_counted_in_z_report` — Godkänd
- `TestJournalminneHandelser.test_opening_float_is_logged` — Godkänd
- `TestJournalminneHandelser.test_opening_float_not_logged_before_count` — Godkänd
- `TestJournalminneHandelser.test_parking_is_logged` — Godkänd
- `TestJournalminneHandelser.test_price_inquiry_is_logged` — Godkänd
- `TestJournalminneHandelser.test_resume_parking_is_logged` — Godkänd

### `tests/test_prohibited_functions.py`

- `TestOtillatnaFunktioner.test_action_print_receipt_refuses_third_print` — Godkänd
- `TestOtillatnaFunktioner.test_article_name_cannot_be_replaced_with_free_text` — Godkänd
- `TestOtillatnaFunktioner.test_article_name_equals_product_name` — Godkänd
- `TestOtillatnaFunktioner.test_done_order_cannot_be_modified` — Godkänd
- `TestOtillatnaFunktioner.test_draft_order_cannot_be_deleted_when_register_active` — Godkänd
- `TestOtillatnaFunktioner.test_marking_texts_are_twice_the_amount_size` — Godkänd
- `TestOtillatnaFunktioner.test_no_paid_order_when_receipt_production_fails` — Godkänd
- `TestOtillatnaFunktioner.test_order_line_name_locked_after_payment` — Godkänd
- `TestOtillatnaFunktioner.test_paid_order_cannot_be_deleted` — Godkänd
- `TestOtillatnaFunktioner.test_paid_order_cannot_be_modified` — Godkänd
- `TestOtillatnaFunktioner.test_third_print_is_refused` — Godkänd
- `TestOtillatnaFunktioner.test_training_mode_does_not_affect_z_report` — Godkänd
- `TestOtillatnaFunktioner.test_training_mode_is_logged_in_journal_memory` — Godkänd
- `TestOtillatnaFunktioner.test_training_receipt_consumes_no_number` — Godkänd

### `tests/test_receipt_output.py`

- `TestKvittoutskrift.test_amount_in_sek_when_foreign_currency` — Godkänd
- `TestKvittoutskrift.test_control_unit_signs_every_receipt_kind` — Godkänd
- `TestKvittoutskrift.test_copy_consumes_no_number` — Godkänd
- `TestKvittoutskrift.test_model_designation_contains_se` — Godkänd
- `TestKvittoutskrift.test_receipt_cannot_be_deleted` — Godkänd
- `TestKvittoutskrift.test_receipt_cannot_be_modified` — Godkänd
- `TestKvittoutskrift.test_receipt_has_all_mandatory_fields` — Godkänd
- `TestKvittoutskrift.test_receipt_refused_when_control_unit_unreachable` — Godkänd
- `TestKvittoutskrift.test_receipt_refused_without_address` — Godkänd
- `TestKvittoutskrift.test_receipt_shows_register_name_with_sequence` — Godkänd
- `TestKvittoutskrift.test_receipt_template_renders_markings` — Godkänd
- `TestKvittoutskrift.test_receipt_uses_sales_location_address` — Godkänd
- `TestKvittoutskrift.test_receipt_with_goods_and_services` — Godkänd
- `TestKvittoutskrift.test_receipt_with_only_goods` — Godkänd
- `TestKvittoutskrift.test_receipt_with_only_services` — Godkänd
- `TestKvittoutskrift.test_return_consumes_a_number` — Godkänd
- `TestKvittoutskrift.test_second_copy_is_refused` — Godkänd
- `TestKvittoutskrift.test_two_registers_have_separate_series` — Godkänd
- `TestKvittoutskrift.test_vat_split_per_rate_in_plain_text` — Godkänd

### `tests/test_registration_unit.py`

- `TestRegistrationUnit.test_session_blocked_without_complete_unit` — Godkänd
- `TestRegistrationUnit.test_t1_unit_created_per_config` — Godkänd
- `TestRegistrationUnit.test_t1_unit_has_sequence` — Godkänd
- `TestRegistrationUnit.test_t2_model_designation_case_insensitive` — Godkänd
- `TestRegistrationUnit.test_t2_model_designation_requires_se` — Godkänd
- `TestRegistrationUnit.test_t2_model_designation_se_accepted` — Godkänd
- `TestRegistrationUnit.test_t6_separate_series_per_unit` — Godkänd

### `tests/test_xml_export.py`

- `TestXmlExport.test_amounts_are_in_sek` — Godkänd
- `TestXmlExport.test_amounts_in_sek_are_unchanged` — Godkänd
- `TestXmlExport.test_company_block` — Godkänd
- `TestXmlExport.test_company_without_org_number_is_refused` — Godkänd
- `TestXmlExport.test_empty_period_exports_header_only` — Godkänd
- `TestXmlExport.test_event_element_named_after_event_type` — Godkänd
- `TestXmlExport.test_export_is_logged_in_journal` — Godkänd
- `TestXmlExport.test_export_log_records_period_and_units` — Godkänd
- `TestXmlExport.test_export_method_does_not_return_invalid_file` — Godkänd
- `TestXmlExport.test_export_without_control_unit_is_refused` — Godkänd
- `TestXmlExport.test_flag_events_carry_ja` — Godkänd
- `TestXmlExport.test_header_elements_present` — Godkänd
- `TestXmlExport.test_invalid_xml_is_rejected` — Godkänd
- `TestXmlExport.test_one_element_per_entry` — Godkänd
- `TestXmlExport.test_period_across_month_boundary` — Godkänd
- `TestXmlExport.test_period_excludes_entries_outside_range` — Godkänd
- `TestXmlExport.test_receipt_event_carries_amounts` — Godkänd
- `TestXmlExport.test_repeated_export_is_identical` — Godkänd
- `TestXmlExport.test_start_after_end_is_refused` — Godkänd
- `TestXmlExport.test_system_block` — Godkänd
- `TestXmlExport.test_two_units_in_one_export` — Godkänd
- `TestXmlExport.test_valid_export_passes_validation` — Godkänd

### `pos_cashregister_se_blackbox/tests/test_blackbox.py`

- `TestBlackbox.test_bridge_overrides_the_contract` — Godkänd
- `TestBlackbox.test_contract_method_exists` — Godkänd
- `TestBlackbox.test_control_code_is_deterministic` — Godkänd
- `TestBlackbox.test_control_code_is_returned` — Godkänd
- `TestBlackbox.test_different_receipts_get_different_codes` — Godkänd
- `TestBlackbox.test_missing_control_unit_serial_is_refused` — Godkänd
- `TestBlackbox.test_receipt_data_carries_what_the_unit_needs` — Godkänd
- `TestBlackbox.test_session_allowed_with_control_unit` — Godkänd
- `TestBlackbox.test_session_refused_without_control_unit` — Godkänd
- `TestBlackbox.test_signing_stores_the_code_on_the_receipt` — Godkänd
- `TestBlackbox.test_silent_unit_is_refused` — Godkänd

---

## 3. Miljö och begränsningar

Testdatabasen skapas med `-D` (utan demodata) och droppas efter
körningen. Testerna kräver ingen kontrollenhetshårdvara: bryggan i
`pos_cashregister_se_blackbox` har en pluggbar transport
(`_blackbox_transport`) vars standardimplementation härleder
kontrollkoden lokalt ur kvittodatat.

XSD-valideringen i `TestXmlExport` körs mot Skatteverkets schema
som ligger i modulens `schemas/`-katalog — ingen nätverksåtkomst
behövs.

