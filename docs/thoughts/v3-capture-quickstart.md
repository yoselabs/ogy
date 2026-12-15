# Capture a fresh v3 knowledge base

Use `just ogy3`; `just ogy` still reads the existing knowledge base.
Choose `entries/` beside `base.yml`, or `facts/` with `base.yml` inside.
`put` starts a fresh directory. Keep batch input files outside it.
Read kind fields with `just ogy3 show --view schema all`.
Prepare a JSON batch in `capture.json`:

```json
{"members":[
  {"address":"area/shop","create":{"area":"shop","says":"Animal reservations."}},
  {"address":"parameter/hold","create":{"area":"shop","value":5,"unit":"days"}}
],"inspection":{"absent":["area/shop","parameter/hold"]}}
```

```sh
just ogy3 put entries --file capture.json --preview
just ogy3 put entries --file capture.json
just ogy3 check entries
just ogy3 show --view context entries
just ogy3 show parameter/hold entries
```

Read the constitution, glossary and work left in context. Partial saves keep work
left visible. Copy **Entry fingerprint** from `show` into `patch.json` as `SEEN`:

```json
{"members":[{"address":"parameter/hold","patch":{"says":"Hold duration in days."}}],
 "inspection":{"targets":[{"address":"parameter/hold","seen":"SEEN"}]}}
```

```sh
just ogy3 put entries --file patch.json
just ogy3 show parameter/hold entries
```

A stale entry fingerprint is refused without saving: show again, inspect the change,
and use its new fingerprint. For each create, put its address in `inspection.absent`.
Add the pain, decision, options and flow in `next.json`; read each kind's schema.
A proposal names an option; its `sets` describe changes. Proposed three days leaves
current five unchanged. Show the question and every option to the owner:

```sh
just ogy3 put entries --file next.json
just ogy3 review entries --cards decision/hold-policy
just ogy3 answer entries decision/hold-policy short --seen DISPLAY --by owner \
  --said 'Use three days.' --where ai:capture/session
just ogy3 show --view readback entries
just ogy3 check entries
just ogy3 check entries --ready flow/launch
```

Copy **Display fingerprint** from review into `DISPLAY`; an answer binds that display.
If stale, review again and show the new card. Record a live paraphrase and session.
Never answer for the owner. An authorized agent choice omits `--by` (prints a hint)
or uses `--by agent`, with `--delegated EVENT` from the owner's effective grant.
Read back paraphrases and speakers. `tests/test_v3_capture.py` exercises both.
Readiness discloses source inspection and verification as not built; it covers built
checks in the named scope only. Pending answers, corrections and switching an
answered decision are not CLI features yet.
