# Error messages (exact text printed)

| code | printed when | text |
|---|---|---|
| E01 | any record fails to parse or a required field is missing | `E01 invalid record` |
| E07 | unit-required fires | `E07 unit required: add --unit pcs, --unit kg or --unit l` |
| E12 | value-mismatch fires | `E12 value mismatch: 40.80 != 40.08` |
| E20 | title-case fires | `E20 bad name` |
| E31 | expiry-past fires | `E31 lot L-0391 is past best_before (2026-05-02): it cannot be sold. Discard it with: pantry discard --lot L-0391 --reason expired` |
| E33 | recall-block fires | `E33 lot L-0412 is in open recall R-01 (Dodoni hummus): it cannot be sold.` |
| E40 | restock on an item with no lots | `E40 use add for a first delivery` |
| E41 | add on an item that already has lots | `E41 item has lots: use restock` |
