# Security wipe: what the knowledge base still says

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Owner, 2026-11-28 (see `docs/thoughts/owner-inputs.md`): the security part goes from the knowledge base and from the code; ogy is
local only, and a security strategy will arrive later as a shelf package. The code side is done on this branch (`ogy serve` binds
127.0.0.1, prints `ogy board: http://127.0.0.1:<port>/`, has no token, cookie, Host/Origin check, CSP or security headers; `any-local-service`
and `asgi-token-gate` are out of `pyproject.toml` and `uv.lock`). The knowledge base was not edited by this work; this note lists what
it must change, found with `just ogy find` and a grep of `docs/kb` for token, cookie, boundary, CSP, loopback, any-local-service.

Every answered decision keeps its answer: an option cannot be edited without a new answer. Each change below is a new option with a
`proposal` on the existing decision (never a second decision settling the same entry); the owner answers it from `ogy review`.

## Proofs on deleted tests

None. `just ogy check` is green on this tree, and no entry names a test from the deleted `tests/test_web_boundary.py`,
`tests/test_web_token.py` or from the removed tests of `tests/test_web.py` (the deleted names were compared against `docs/kb`).
So no stand-in tests were needed. `tests/test_view.py` still exists here, and `product/inspection/interface/view` still proves
through it.

## Entries to change

| entry | what it says now | proposed change |
|---|---|---|
| `software/cli/decision/view-server-substrate` (answered `mirror-on-shelf`, 2026-11-22) | Option label: "Mirror a2kay's shape (loopback server, **token**, health check) on shelf packages ..." | Add an option "Loopback server and health check on shelf packages, no authentication; a security strategy comes later as a shelf package", with the owner's 2026-11-28 words as `proposal.heard`. The answered option stays as history. |
| `product/inspection/decision/view-command-contract` (answered `serve-default`) | Question and option say "ogy view serves on loopback and prints the address". | Nothing security-specific is said besides loopback, which still holds (127.0.0.1 only). Optional: a new option naming `ogy serve`, "loopback only, no authentication". Low priority. |
| `software/mcp/decision/service-owner` (answered `detached-owner`) | Context says "shelf any-local-service already publishes the bound address for the serving lifetime; ogy serve uses it." | The code no longer uses any-local-service; the sentence is now false. Context is not an answer, but the sentence needs the owner's word: propose an option for the same question with a context line "ogy serve binds 127.0.0.1 itself and prints the address", or a context edit the owner approves. |
| `software/storage/dependency/shelf` (not agreed, from code) | `pin` ends with `any-local-service >=0.1,<1`. | Drop that item from `pin` (a plain `ogy put` field update; the entry is a dependency, not a decision). `asgi-token-gate` was never listed. |
| `software/cli/decision/view-lock-model` (answered `per-write-lock`) | Mentions a version token "checked inside the write lock" in context. | That is the optimistic concurrency token (`ogy.inspect`), not authentication; it stays. No change. |
| `software/ontology/decision/answer-where-ui` (option `yes-ui-token`) and `product/inspection/interface/board` | `ui:board/<token>` as the `where` of a board answer. | Not security: it is a random per-answer tag (`secrets.token_hex(4)` in `web/answers.py`), not a credential. No change; named here so nobody wipes it by mistake. |
| `product/inspection/decision/human-decision-mode`, `software/viewing/rule/one-mention-path` | "version token", "identity token". | Not security. No change. |
| `contexts-above-areas`, `product/inspection/removed.yml` | "boundary stubs", "labelled boundary". | Not security. No change. |

Nothing in `docs/kb` mentions the one-use exchange code, the session cookie, `x-ogy-token`, Host or Origin checks, same-origin or
JSON write checks, CSP or security headers, `BoardBoundary` or `docs/serve-hardening.md`; that behaviour lived only in code and in
`docs/serve-hardening.md`, which now says: local only, no authentication.

## Not in the knowledge base

`docs/design/board/qa/lab30-adapter.mjs` (a lab) still sends a CSP header in its own throwaway server; it is not `ogy serve`
and was left alone.
