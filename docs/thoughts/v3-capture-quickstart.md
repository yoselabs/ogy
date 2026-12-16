# Capture a fresh v3 knowledge base

Use `just ogy3`; `just ogy` still reads the existing knowledge base.
Choose `base=entries` to name the document root beside `base.yml`.
`put facts` creates `facts/entries/` and `facts/base.yml`; `facts` and `facts/entries` select the same base.
Keep batch input files outside it; read `just ogy3 show --view schema all` first.
Save this as `capture.json`; the missing decision remains work left until next.json:
```json
{"members":[
 {"address":"area/shop","create":{"area":"shop","says":"Animal reservations."}},
 {"address":"parameter/hold","create":{"area":"shop","because":["decision/hold-policy"],"value":5,"unit":"days"}}
],"inspection":{"absent":["area/shop","parameter/hold"]}}
```
```sh
base=entries # the document-root spelling
just ogy3 put "$base" --file capture.json --preview
just ogy3 put "$base" --file capture.json
just ogy3 show --view context "$base"
just ogy3 show parameter/hold "$base"
```
Read the constitution, glossary and work left. Copy **Entry fingerprint** into SEEN
in `patch.json` below. A proposal never changes five days before an effective answer.
```json
{"members":[{"address":"parameter/hold","patch":{"says":"Hold duration in days."}}],
 "inspection":{"targets":[{"address":"parameter/hold","seen":"SEEN"}]}}
```
```sh
just ogy3 put "$base" --file patch.json
just ogy3 show parameter/hold "$base"
```
A stale patch is refused without saving: show again, inspect, use the new fingerprint.
Save this complete next batch as `next.json`:
```json
{"members":[
 {"address":"pain/abandoned-reservations","create":{"area":"shop","says":"Animals wait for adopters who never return.","wanted":"Animals reach suitable homes promptly."}},
 {"address":"decision/hold-policy","create":{"area":"shop","says":"How long should the shop hold an animal?","because":["pain/abandoned-reservations"],"uses":["parameter/hold"],"options":[
   {"id":"short","label":"Hold for three days.","sets":{"parameter/hold":{"value":3}}},
   {"id":"long","label":"Hold for five days.","sets":{"parameter/hold":{"value":5}}}]}},
 {"address":"decision/capture-grant","create":{"area":"shop","says":"May the agent choose the holding period?","because":["pain/abandoned-reservations"],"options":[
   {"id":"allow","label":"Agent may choose the holding period.","delegates":{"targets":["decision/hold-policy"],"when":{"text":"Only this capture run."}}},
   {"id":"owner","label":"Owner chooses the holding period."}]}}
],"inspection":{"absent":["pain/abandoned-reservations","decision/hold-policy","decision/capture-grant"]}}
```
```sh
just ogy3 put "$base" --file next.json
just ogy3 review "$base" --cards decision/capture-grant
```
Show the question and every option. **STOP: wait for the owner's own words.**
If words fit two options, ask again. Only after an unambiguous live answer, record:
```sh
just ogy3 answer "$base" decision/capture-grant '<chosen option>' --seen '<Display fingerprint>' --by owner \
  --said '<your one-line paraphrase of what the owner said>' --where '<session>'
just ogy3 show --view readback "$base"
```
If refused as stale, review again, show the new display and get the owner's assent
before recording it. Never reuse assent to an older display or answer for the owner.
If the owner chose allow, copy EVENT from the `event:` line of that effective owner
answer to `decision/capture-grant -> allow` in read-back. Then review the hold:
```sh
just ogy3 review "$base" --cards decision/hold-policy
```
With that grant, the agent chooses within its scope and records its own choice:
```sh
just ogy3 answer "$base" decision/hold-policy '<chosen option>' --seen '<Display fingerprint>' \
  --delegated '<EVENT>' --said '<your one-line paraphrase of your choice>' --where '<session>'
```
Omitting `--by` records the agent and prints the hint. If the owner chose owner,
show the hold card, **STOP**, and wait for an unambiguous live answer instead:
```sh
just ogy3 answer "$base" decision/hold-policy '<chosen option>' --seen '<Display fingerprint>' --by owner \
  --said '<your one-line paraphrase of what the owner said>' --where '<session>'
```
```sh
just ogy3 show --view readback "$base"
just ogy3 check "$base"
```
Read back both paraphrases and speakers; check must have no holes, waiting or repairs.
Use `--pending` for a conditional answer and `--note TEXT` for a hedge. A fresh
unconditional choice closes the pending account; switching effective choices is supported.
Pending-to-pending corrections remain refused. Source inspection and verification
are not built. Script: `tests/test_v3_capture.py`.
