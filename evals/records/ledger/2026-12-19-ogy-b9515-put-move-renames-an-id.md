### ogy-b9515 `put` `move: {id}` renames an entry; citations and history follow (2026-12-19)

**Untested as an agent eval**; deterministic writer and history change. The owner's decisions `id-is-permanent` and `moving-entries` say an id changes only through a move that names the new address wherever the old one was, with agreements following; `put`'s `move` member only changed the area, so a rename was impossible.

Design. (1) `move: {id: <new id>}` is a `put` member and the only way to rename; a batch of id moves holds nothing else (no second verb, no mix with edits to the renamed entries). Areas are cited by bare id and are refused. (2) `renames.renamed_snapshot` re-keys the entries and rewrites every exact citation of an old address (keys, values, `kind` beside `id`; `#part` suffixes follow) in all entries in one pass, so entries renamed together that cite each other come out right. (3) History files stay create-only and byte-identical. Each rename adds one `move` event (`from` = old address; `before` = `after` = the renamed entry; `base`/`follows` join it to the entry's chain). `History.events` and `.content` are the stored files with the aliases of the move events applied (`history_moves.followed`: addresses and content fingerprints renamed, identical objects when nothing moved); `stored_events`/`stored_content` are what is written. Sealed receipts and answer bindings are checked on the stored form. (4) The old id is reserved by `removed_identities` (a moved-from id), so create and rename refuse it. (5) Refusals: new id used or reserved (a withdrawn id too), unknown target, bad id, area kind, duplicate or mixed batch, stale `seen`; a refused batch writes nothing. The rename is not a loss: `preview_losses` skips moved addresses.

New code is `history_moves.py` and `renames.py`; the writer, `resolve_history`, reservations and `validate_history` change by a few lines each.

Tests: tests/test_v3_id_move.py.
Record: ogy-b9515.
