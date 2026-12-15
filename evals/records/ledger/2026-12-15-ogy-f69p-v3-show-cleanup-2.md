### ogy-f69p, ogy-qvli, ogy-sdbi v3 show cleanup 2 (2026-12-15)

**Untested as an agent eval**; deterministic regression only, no eval ran. The identity fields, the principle test and the work counts
line are read from their owners (schema, reasons, work), not typed again in the show views. `show --view diff` also names answers added,
removed or moved between pending and effective. `show --view impact` marks each option reference proposed or effective with its option
id, says it is direct, and counts an area's implicit members instead of listing them.
Record: ogy-f69p, ogy-qvli, ogy-sdbi.
