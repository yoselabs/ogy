### ogy-ex9v7 The v3 entry-route kinds are declared once (2026-12-16)

Untested as an agent eval; no skill, ontology text or checker changed. `Entry.kind` in `src/ogy/v3/schema.py` was an enum string and `Entry.source` repeated the same four kinds in its source table; both now come from `ENTRY_SOURCES`, so the enum is its keys in the same order (`enum:start,interaction,event,schedule`, checked equal before and after) and an invalid kind is refused as before. The v3 model and reference-walk tests stay green. The same pass left ogy-2mm1h, ogy-0ey7h, ogy-i03r7, ogy-ka0hd and ogy-lf82e as they are, each with its reason on the bead and in `docs/thoughts/one-version.md`. Gate: bare `just check`.
Record: ogy-ex9v7.
