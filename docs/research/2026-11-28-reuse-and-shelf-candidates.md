# Reuse and shelf candidates: what our code should not be writing

Prototype code, screenshots and check scripts under `docs/design/board/{labs,qa,shots}` were removed on 2026-12-25. Paths to them below are read at [commit 69a00dab8420](https://github.com/yoselabs/ogy/tree/69a00dab8420/docs/design/board).

Date: 2026-11-28. Read-only assessment. Nothing was adopted, promoted, or changed in the shelf or in `pyproject.toml`.
The shelf was read at the pinned tag `blueprint-v0.12.1` (`git show blueprint-v0.12.1:...`). The local checkout is older than that tag.
Method: four independent read-only reviews, one per area: Python core, Python surfaces and tests, web, and lab30. This file merges their reports.
I re-checked the load-bearing claims myself. They are marked **(verified)**. Everything else cites the file and line the reviewer read.
Eval: untested. This is research, not an ontology, skill or checker change.

## 0. Verdict in one screen

| Area | Lines | Realistic reduction | Where it comes from |
|---|---|---|---|
| Python core (model, storage, checks, migrations) | 6062 + 651 YAML | about 330 lines (5%), about 510 with the two risky rewrites | patterns, not libraries |
| Python surfaces (CLI, MCP, write path, projections, git) | 6050 | about 585 lines, 265 of them from deleting the legacy page | patterns, and evolving shelf packages we already pin |
| Tests | 8471 | about 70 lines | shared fixtures |
| Web server | 1081 | about 270 lines, 200 of them by promoting into the shelf | finishing an existing shelf request |
| Front end (authored JS) | 4890 + 3336 lines of dead JSON | about 3341 lines of dead data, about 250 lines of code by patterns, about 500 with lit-html | decisions the owner already made, implemented |
| lab30 renderer | about 1531 dense lines (184 KB) plus tools | about 4400 lines of generated HTML and about 1000 nLOC of tooling are cheap; the router (about 1055 nLOC) depends on a spike | dead tooling; the router question |

The honest headline has three parts:

1. **No new third-party Python library earns its place.**
   - pydantic is already pinned and is underused.
   - networkx, LinkML, SHACL, Datalog, lark, typer, jinja2, deepdiff, dulwich and syrupy were each weighed and each rejected by a concrete constraint (§2).
2. **The pattern misses are real and spread across the code.**
   - The same hop language is interpreted three times.
   - The same schema walk is written about eight times.
   - The same command is registered three times.
   - The same page lifecycle is copied into about eight views.
   - The same "spread with minimum pitch" is written four times in lab30.
   - That is the doubly valuable class the owner asked for, and §3 lists all of it.
3. **The biggest single finding is not about libraries: owner decisions that were taken and never implemented.**
   - `frontend-vendored-libraries = layout-and-render`: lit-html is vendored, but **no JS file imports it (verified, 0 files)**. The board builds its DOM by hand through `h()`, with 448 call sites.
   - `board-follows-agent-calls = push`: the board polls `/api/version` every 10 s (`live.js:9,30-37`). It also reloads only the standing facts, never the inspection (`main.js:55`), so the waiting and owed facts disappear after any outside write (`area.js:79`). This is a bug.
   - `view-contract = shared-hints`: `static/view-contract.json` is 3336 lines that are served (`api.py:76`, `boundary.py:62`) but **read by no JS file (verified)**.
   - lab30 hand-writes layout and routing again (`route.js`, `channels.js`, `layout.js`). The same decision's stated reason is "Layout is the one thing that must not be home-made again". Production already routes with ELK (`static/js/graph/elk-layout.js:32-63`).

## 1. Catalogue per area

### 1.1 Python core (`src/ogy`, 6062 lines)

| Module group | Lines | What it does | Verdict |
|---|---|---|---|
| Kind language: `kinds.py` 395, `declared.py` 109, `ontology.py` 210 | 714 | pydantic models of kind files and `ontology.yml`, cross-checked | **Keep.** Already schema-driven. `kinds.py` sits 5 lines under the 400 cap, so the role models need a `kindroles.py` split before anything grows there. |
| Kind lints: `kindlint.py` 389, `kindlint_change.py` 80 | 469 | Cross-kind reference checks returned as sentences | Some in-model checks are written as loops (P9); role-field references are listed three times (P8) |
| Entry model and paths: `model.py` 201, `layout.py` 177, `paths.py` 117, `hops.py` 7 | 502 | Address parsing, file placement, link-path language | Hops interpreted three times (P1); `<layer>/<area>/<tail>` split by hand in seven places (P10) |
| Field validation: `fieldtypes.py` | 196 | Per-FieldType hand checks on untyped dicts | P11 (risky) |
| Loading: `snapshot.py` 211, `source.py` 151 | 362 | One loader over a git-porcelain Source | **Keep** the loader. "Load all links" is duplicated (P3). |
| Checks: `check.py` 202, `flowcheck.py` 211, `lints.py` 51, `requires.py` 116, `evidencecheck.py` 93, `evidence.py` 133, `terms.py` 206 | 1012 | Registry of check functions (`check.py:167-180`) | **Keep** the registry. Graph fixpoints are re-written (P7). |
| Migration: `kindchange.py` 208, `retype.py` 250, `migrate.py` 208 | 666 | Migration ops declared as a diff inside the current kind file, applied by sniffing the data | P12, owner's decision |
| Removal and moves: `removed.py` 398, `removal.py` 203, `moves.py` 177, `relocate.py` 143, `removed_moves.py` 75, `base.py` 102 | 1098 | Tombstone ledger plus move detection | **Keep** the design. The envelope is hand-validated (P5). |
| Printers: `readers.py` 177, `kindmap.py` 100, `kindtext.py` 116, `inspect.py` 230, `inspection_values.py` 61 | 684 | Presentation | **Keep.** `readers._walk` is a second hop interpreter (P1). |

### 1.2 Python surfaces (6050 lines) and tests (8471 lines)

| Module group | Lines | What it does | Verdict |
|---|---|---|---|
| `cli.py` 361, `commands.py` 179, `ops.py` 411, `mcp_server.py` 213 | 1164 | Parse arguments, run one operation, print it two ways | Commands registered three times (P2); argparse built by hand while verb-cli is pinned (S4) |
| `render.py` 268, `wire.py` 149 | 417 | Prose for people, TSV for agents | `wire.py:30-80` builds dataclass rows by hand (P16) |
| `writes.py` 324, `put.py` 226, `edit.py` 147, `reply.py` 342, `rounds.py` 104 | 1143 | Batched write: copy, write, check, restore | Hand-written transaction (P13); reply regexes matched in three places (P4); **clock bug** at `put.py:217` (verified: `utc_now()` ignores the injected `now`) |
| `settle.py` 308, `status.py` 360, `review.py` 129, `show.py`, `find.py`, `pages.py`, `owing.py`, `workcause.py` | about 1150 | Decision projections | `Decision` is already an event-sourced fold. **Keep.** Lookups are linear scans (P6). |
| `target.py`, `hooks.py`, `affected.py`, `history.py`, `since.py`, `semdiff.py`, `restamp.py`, `ledgers.py` | 831 | Git and history | `RealRepo(...)` is built inline about 15 times; raw `run` calls are used where typed verbs exist (P14, S3) |
| `built.py` 194, `stamping.py` 161, `receipts.py` 129, `coverage.py` 62 | 546 | Built lines from pytest | **Keep.** They do not reimplement any-gate Receipts or test-reach: different records. |
| `init.py` 374, `prek.py` 56 | 430 | Setup and doctor | `doctor` re-derives what `init` plans (P15) |
| `view.py` 183, `viewpage.py` 38 | 221 | Legacy `serve --out` list page (`cli.py:101`) | Delete (D3), owner's decision |
| tests | 8471 | Plain pytest, end to end through `cli.run` | Duplicated helpers; MCP client boilerplate written 18 times (T1, T2) |

### 1.3 Web server (1081 lines)

| File | Lines | Verdict |
|---|---|---|
| `boundary.py` | 106 | Browser authority layer in front of shelf's gate. It exists because `BrowserTokenGate` puts the token itself in the cookie, and because shelf `run` keeps uvicorn's server header. **Promote into the shelf** (S1); already requested in `docs/serve-hardening.md:38-62`. |
| `serve.py` | 137 | `:50-96` overrides exist only to set `server_header=False` (S1) |
| `token.py` | 83 | About 45 lines duplicate asgi-token-gate's 0600 token-file handling (S1) |
| `answers.py` | 120 | Hand body validation `:37-65`; errors mapped twice, `:85-88` and `:104-107` (P17) |
| `spotlight.py` | 192 | Hand SSE frames `:152-176` (L3) |
| `api.py`, `cache.py`, `standing.py`, `sketch.py`, `reach.py` | 404 | **Keep.** The ETag helper (`api.py:26-34`) and the lock discipline carry real weight. `/api/reply` and `/api/entry` have no board caller (D5). |

### 1.4 Front end (60 authored files, 4890 lines)

| Piece | Verdict |
|---|---|
| `ui/dom.js` `h()`, 448 call sites; signature memos in 6 files; 50 `replaceChildren` calls; generation counters | These are what lit-html removes, and the owner decided for it (F1) |
| About eight views repeat the same lifecycle skeleton | One page lifecycle (P18) |
| `state.js` 53 lines | Only `applyDocument` is dispatched; `select`, `pin`, `spotlight` and `camera` are dead (`state.js:26-45`); `store` is never imported (D4) |
| `model/adapt.js` 101 lines | `node.detail` is read nowhere else; `enrich` is O(n²) (`:62-90`) (D4) |
| Emitter written 4 times; three "is typing" predicates; two global keydown listeners | P19 |
| `router.js` 47, search ranking 111, `graph/edges.js`, `graph/elk-layout.js`, `spotlight/highlight.js` | **Keep** (§4) |

### 1.5 lab30 (`docs/design/board/labs/lab30`)

`wc -l` misleads here: lines run up to 200+ characters, and `route.js` is 75 lines but 8.2 KB. Sizes are therefore given in nLOC (bytes/40).
- Router cluster: `route.js`, `routes.js`, `channels.js`, `ports.js`, `paths.js`, `labels.js`, 42 KB, about 1055 nLOC.
- `qa/`: 757 + 412 lines.
- `shots/`: 16 probe scripts with a second CDP client (`shots/cdp.mjs`).
- Checked-in standalones: a 1364, b 1474, c 1573, d 2023 lines, 940 KB in all.

What lab30 built is a published algorithm, written by hand:
- `route.js:6-10` builds an orthogonal visibility graph.
- `route.js:29-52` runs A* over (node × direction) states with bend and crossing costs.
- `channels.js` does nudging and track assignment.
- Together that is Wybrow, Marriott and Stuckey, "Orthogonal Connector Routing" (GD 2009), which libavoid implements (cited from memory).
- `channels.js:8` calls its step "left-edge", but `place()` at `:76-85` is a greedy nearest-free placement, not Hashimoto and Stevens' left-edge sort.

The strategy's scaling claims do not hold on the repo's own evidence:
- 29D's grid router took 281 s on the synthetic set.
- README:56 says the 30A router "needs minutes on 288 to 365 cards", and the ogy-kb and synthetic standalones were never built.
- `routes.js:37-94` routes every piece for every band. The contract makes that unavoidable: the 22u stub differs per band, so strategy D5's "most routes are the same in every band" contradicts D7.
- Hot spot: `route.js:30` allocates four grid×4 arrays on every route call.

## 2. Third-party candidates

| Candidate | For | Verdict | Why |
|---|---|---|---|
| pydantic 2.14.3 (pinned) | removed-ledger envelope, `config.py`, `answers.py` bodies, kind lints | **Use more** | Already the kind language; no new dependency |
| networkx | `graph.py`, `flowcheck.py` | No | About 60 lines of BFS; `graph.closure` already covers it (P7) |
| LinkML / jsonschema / SHACL / pyDatalog | the kind language and `requires` | No | Settling, glossary, flow, layers, owing, `or_answered` and `=@fingerprint` have no form there. The cheap win is `Kind.model_json_schema()` for editor validation, which deletes nothing. |
| typer / click / cyclopts | `cli.py` | No | argparse-mcp needs an argparse parser (`mcp_server.py:193`). The shelf path is S4. |
| lark / parsy / pyparsing | reply grammar | No | Already a regex table (`reply.py:42-47`). The miss is parsing once (P4). |
| jinja2 | `view.py` | No | Delete the legacy page instead (D3) |
| syrupy, any-recorded-fixture | goldens | No | `testing.md` bans transcript snapshots; the one golden is 3 lines (`tests/contracts/test_tool_list.py:31-35`) |
| pytest-bdd | tests | Owner's call | AGENTS.md says plain pytest; adopting it adds, it does not reduce |
| dulwich / pygit2 | git | No | git-porcelain wraps the binary by design |
| rapidfuzz | `near.py` | No | difflib over small lists |
| **sse-starlette** 3.7.x (already in `uv.lock` through mcp; latest 3.7.1) | `spotlight.py:152-176` | Yes, small | Deletes the hand frames, retry line, keepalive and headers. Must become a direct dependency. Licence BSD-3 from memory. |
| **watchfiles** (already in `uv.lock` through fastmcp) | the push fix | Yes, with the push fix | `awatch(kb, ontology)` publishes a `version` event; it also removes `cache.py`'s stat walk on every request (`:76-89`) |
| @preact/signals-core 1.14.x (MIT) | front-end emitters | Not now | A 12-line in-house emitter (P19) gets most of the win without a new vendored-libraries decision |
| minisearch 7.2 / fuse.js | search | No | Ranking by kind order and part penalty stays ours |
| navigo / URLPattern | `router.js` | No | It tracks the Back index; 47 lines |
| htmx, lit web components | board | No | A graph drawn from JSON; no reuse |
| **libavoid-js** 0.5.0 (2026-11-26, two days old; 0.4.5 is what consumers peg), LGPL-2.1+, about 979 KB WASM | lab30 A* and nudging | **Spike, 1 day** | Would delete about 400 nLOC net. Risks: inline base64 WASM, async boot, and LGPL under contract decision 12 (one standalone file). It has no minimum-stub parameter and no hop-room guarantee (C8). |
| **elkjs 0.12.1** (vendored, EPL-2.0) layered + ORTHOGONAL + FIXED ports + INCLUDE_CHILDREN | lab30 layout + routing | **Spike alternative** | Deletes about 750 nLOC net (`layout.js`, most of `joined.js`, `route.js`, `channels.js`, `labels.js`), and it is what production already does. Caveats: elkjs has no libavoid (0 hits in the bundle), and `fixed` does not route. It also loses the hand reading order unless partitions rebuild it. |
| JointJS manhattan / router-avoid (MPL-2.0), maxGraph (Apache-2.0), dagre (MIT), yFiles (commercial), PathFinding.js (2016), ngraph.path | lab30 routing | No | A whole framework, no nudging, no orthogonal routing, the licence, or only 20 nLOC saved |
| @chenglou/pretext 1.0.0 (MIT) | lab30 wrap | No | Predicts CSS greedy wrap, not balanced; its breaks are not "spaces and after hyphens"; it still needs canvas |
| tex-linebreak, CSS `text-wrap: balance` | lab30 wrap | No | Different objective; does not apply to SVG `tspan` |
| d3-zoom 3.0.1 (ISC), @panzoom/panzoom 4.6.2 | `camera.js` (20 lines) | No | Several files, or CSS transforms; the contract fixes the wheel at `exp(-deltaY/500)` |
| yoga-layout 3.2.1 | lab30 pills | No | About 40 nLOC for an inlined WASM |
| playwright-core 1.65.1 (Apache-2.0) | `qa/lib/cdp.mjs` | Not now | 140 nLOC for the repo's first `package.json`. The real problem is the duplicate CDP client in `shots/` (D2). |
| pixelmatch + pngjs | `sheet/compare.mjs:23-58` | No | Decode in the headless page we already drive (L2) |
| esbuild 0.28 | `build.mjs` string splicing | Low priority | Better structure, about 0 net lines. Native modules do not load from `file://`. |

## 3. Pattern misses (the doubly valuable class)

Line counts are net, after the new code is written. Cost is in days.

### Python core

**P1. One typed hop AST, one kind-level stepper.**
- The path language is interpreted three times:
  - entries: `paths.py:99-117`;
  - kinds, for marking: `readers.py:50-80`;
  - kinds, for owing: `owing.py:38-53`.
- Hop strings are re-split on every call (`kindlint.py:278`, `requires.py:46`, `paths.py:87,92`).
- Hop tokens are hard-coded although `hops.py` defines constants for them.
- **Latent bug:** `readers.py:65-76` steps through `kind.fields` only, while owing also adds common fields (`owing.py:29-31`). A readers path past the common `because` field (`goal.yml:14`) stops dead.

```python
@dataclass(frozen=True)
class Fwd: field: str; key: str = ""; values: frozenset[str] | None = None
class Back(Fwd): ...
class Parent: ...
class Parts: kind: str
class Derived: what: Literal["id", "address", "fingerprint"]
type Hop = Fwd | Back | Parent | Parts | Derived       # parsed once, in the Requirement/Picked validators

def kind_step(kinds, here: set[str], hop: Hop) -> set[str]:   # readers and owing both call this
    match hop:
        case Parts(kind): return {kind} & set(kinds)
        case Parent():    return {p for k in here for p in kinds[k].part_of}
        case Back(f) | Fwd(f): ...
```

About −35 lines, confidence 0.7, 1.5 d. It also fixes the latent bug.

**P2 (core). One schema-directed fold (visitor) over an entry's values.**
- The same walk (by FieldSpec, into `holds: list` parts, into `sets` keys) is written about eight times:
  - `moves.py:35-78`
  - `kindchange.py:50-99`
  - `links.py:42-57`
  - `fieldtypes.py:86-105,163-196`
  - `check.py:49-67`
  - `snapshot.py:154-169`
  - `terms.py:42-52`
  - `inspect.py:83-118`
- Leave `retype.py` out: it mutates raw YAML in place to keep the author's style.

```python
class Visitor(Protocol):
    def link(self, text: str, at: Loc) -> str: ...
    def name(self, kind: Kind, field: str, at: Loc) -> str | None: ...
def fold(ont, kind, fields, v: Visitor, at=Loc()) -> dict: ...   # the one recursion
# moves.rewrite_fields = fold(..., Renamer(rename)); links.link_items = fold(..., Collector())
```

About −70 lines, confidence 0.5, 2.5 d. Risk: the rename/drop order in `kindchange._reshaped`.

**P3. One link graph per snapshot.**
- `LinkIndex` (`paths.py:58-77`) already resolves every link once.
- Other modules re-resolve the whole kb anyway:
  - `graph.links_of/incoming` (`graph.py:24-43`)
  - `removal.refusals` (`removal.py:115-119`)
  - `evidencecheck._grounded` (`:58-61`)
  - `inspect._relations` (`:149`)
- Fix: keep each Resolution and the parent edge in the index. About −45 lines, confidence 0.65, 1.5 d.

**P4. Parse the reply once into typed items.**
- The regexes run again in `_apply` (`reply.py:263-286`), `_labels` (`:327-333`) and `_rest` (`:336-342`).
- Fix: `Yes | Change | No | Choose | Fill` dataclasses plus `match`. About −25 lines, confidence 0.75, 1 d.

**P5. Ledger envelope as pydantic models.**
- `removed.Item`, `Parent` and `Ledger` are dataclasses with hand parse and dump (`removed.py:52-87,108-197`).
- The rewrite: `Item(BaseModel, frozen=True, extra="forbid")`, a `model_validator` for the id/kind/parent agreement, and a 6-line `ValidationError` → `Problem("bad-removed")` map.
- About −50 lines, confidence 0.7, 1 d. `config.py:53-64` gets the same treatment: −12 lines, 0.8, 0.25 d.

**P6. Identity map for decisions.**
- `next(d for d in decisions(snapshot) if ...)` is a linear scan, at `status.py:124`, `writes.py:269,294` and `reply.py:161,237`.
- `status()` is called per entry by `review.py:49`, `find.py:44` and `pages.py:49`: O(n·d).
- `decisions()` caches through a private attribute with a `noqa` (`settle.py:128-130`).
- Fix: `Snapshot.decisions: dict[Address, Decision]` as a `cached_property`. About −15 lines, confidence 0.85, 1 d. It is a real speed-up.

**P7. Reuse `graph.closure`.**
- `flowcheck.reach` (`:100-110`), the backward fixpoints at `:111-119` and `:165-174`, and `lints._leads_back` (`:27-37`) are all closures, forward or over reversed edges.
- About −25 lines, confidence 0.7, 0.5 d.

**P8. Declare role-field references once.**
- The (kind, field) pairs that Settling and Flow name are listed by hand at `kindlint.py:336-348`, `readers.py:95-121`, `kindlint.py:55-61` and `ontology.py:137-157`.
- Fix: `Annotated[str, FieldOf(...)]` metadata plus one generator. About −30 lines, 0.55, 1 d.

**P9. Kind lints as model validators.**
- The checks at `kindlint.py:65-99,126-135,291-297` belong on `FieldSpec`/`Kind`, like `kinds.py:147-164` already does.
- About −25 lines, 0.5, 1 d. Needs the `kindroles.py` split first.

**P10. One KbPath parser.**
- `<layer>/<area>/<tail>` is split in `model.py:55-80`, `layout.py:36-78`, `retype.py:35-48,62-107` (three near-identical blocks), `moves.py:127-130`, `relocate.py:30-46` and `removed.py:95-101`.
- About −25 lines, 0.5, 1 d.

**P11. Per-kind pydantic entry models** via `create_model` from FieldSpec.
- `fieldtypes.py` would drop to about 120 lines, and JSON Schema for kb YAML and `put` comes free.
- A pre-pass is still needed for unknown-field, needs-migration and bad-key.
- About −60 lines, 0.35, 3 d.

**P12. Migrations as an ordered, versioned chain (Alembic/upcaster style). Owner's decision.**
- Today:
  - ops live forever in the current kind files (`kinds.py:271-331`, 13 kind files);
  - old state is detected by sniffing the data (`fieldtypes.py:180-187`, `check.py:69-94`, `layout.py:71-72`);
  - the old ontology is rebuilt by inverting the ops (`kindchange.py:125-180`).
- With a recorded applied-migration id, "needs migration" becomes one version compare, and old declarations can be squashed.
- This changes the README "Kind changes" contract. About −120 lines, 0.3, 6 d. It is the largest structural win in the core.

### Python surfaces

**P2. One command table (command pattern).**
- A verb is registered three times: the `cli.py` groups, `HANDLERS` (`commands.py:156-179`) and the name lists at `mcp_server.py:39-44`. A fourth list is `READS` in `test_tool_list.py:19`.
- The 22 handlers at `commands.py:21-153` are near-identical.

```python
@dataclass(frozen=True)
class Verb:
    run: Callable[..., Run]; args: Callable[[Namespace], dict]
    agent: Callable | None = None; person: Callable = render_lines
    writes: Literal["no", "adds", "overwrites"] = "no"
VERBS = {"impact": Verb(ops.run_impact, lambda a: {"text": a.address}, wire.impact, render.render_impact), ...}
def handle(name, target, args, *, agent):
    v = VERBS[name]; done = v.run(target, **v.args(args))
    return done.verdict, (v.agent or v.person)(done.value) if agent else v.person(done.value)
# mcp_server.annotations() and WRITES_* read Verb.writes
```

About −90 lines, 0.6, 2.5 d.

**P13. Unit of work for the batched put.**
- `writes.commit` (`:94-128`) copies every file, writes, runs the check over the whole repository, then restores on failure (`restore :75-81`, `findings_after :131-144`).
- `Editor.snapshot()` re-reads the whole kb (`edit.py:26-27,66,94,108`), and `reply.py` builds it 7 times.
- Fix: an overlay `{rel: data}` that the snapshot is built from (as `since.py:88` already does). Check before writing; then one atomic write per file.
- About −60 lines, 0.45, 6 d, high risk. It is the biggest correctness and performance gain on the write path.

**P14. Ports and adapters for git.**
- `RealRepo(repo, ambient=os.environ)` is built inline about 15 times (`target.py:58,77`, `hooks.py:43,51`, `affected.py:42,60`, `history.py:80`, `since.py:54,81`, `restamp.py:53`, `ledgers.py:131`, `init.py:171`, `source.py:44,88-89`).
- `hooks.py:52-55,66` hand-runs write-tree, commit-tree and symbolic-ref, where `commit_tree()` and `branch()` exist.
- `_index_env` is duplicated (`affected.py:35-37`, `hooks.py:49-50`).
- "Snapshot at a commit, migrated" is cached three ways: `since._whole`, `restamp.py:56-60` and `ledgers._Branch :121,133-135`.
- Fix: `Target.git: Repo` (with git-porcelain's `fake.py` for hermetic tests) plus one `snapshots.at(...)`. About −55 lines, 0.65, 2.5 d.

**P15. Desired-state planning for `init`/`doctor`.**
- Today `doctor` (`init.py:305-374`) re-derives what `init` plans (`:258-288`).
- After: `plan(repo) -> {rel: text}`; `init` writes the differences; `doctor` reports them, keeping its few special cases.
- About −45 lines, 0.55, 2.5 d. `test_init.py` probably pins doctor's exact messages.

**P16. Generic dataclass rows in `wire.py:30-80`** over `dataclasses.fields`. About −30 lines, 0.6, 1 d.

**One clock, one lock.**
- `Clock` is defined twice (`writes.py:28`, `removal.py:22`), and "now" is computed as local time in one place and UTC in another.
- `ops.run_remove` (`:309-328`) re-implements `writes.locked` (`writes.py:42-51`).
- Fixing both also fixes `put.py:217`. About −18 lines, 0.9, 1 d.

### Web and front end

**P17. One error → status map.** `ConflictError` → 409 and `RefusalError` → 400 are caught per route (`answers.py:85-88,104-107`), although `serve.py:118` already maps them. Together with pydantic bodies: about −37 lines, 0.8, 1 d.

**P18. One page lifecycle (template method) for about eight views.**
- Examples: `area.js:61-97`, `lifecycle.js:147-205`, `owed.js:118-136`, `waiting.js:121-138`, `sketch/view.js:91-143`.
- The skeleton each one repeats: subscribe to live and store, an error notice, loading, not-found, the standing-version gate, the signature skip and a generation counter.

```js
// ui/page.js, about 35 lines, replaces the skeleton in every view
export const mountArea = page({
  select: (model, route) => areaView(model, ...route.segments),
  missing: words.noArea,
  draw: (view, facts, standing) => [pageHead(view, facts, standing), ...sections(view, facts)],
});
```

- Also fold in the identical `get layer()` getters, the crumb prefix written out in 7 files, and `notice()`, defined 4 times.
- About −165 lines, 0.75, 2.5 d. No new decision is needed.

**P19. One emitter, one keymap, shared words.**
- The emitter is written 4 times (`state.js:5,50`, `router.js:14,23,31-33`, `live.js:4-7,32`, `spotlight/controller.js:25,30-32`).
- There are 3 "is typing" predicates and a hand `g w` chord timer (`waiting.js:166-190`).
- `couldNotRead` is repeated in 11 files and `loading` in 12.
- About −50 lines, 0.75, 1.5 d.

**P20. One live channel: the push fix.**
- The hub gains a `version` event (watchfiles on the server), and the client reloads both the inspection and the standing facts when it arrives.
- Deletes the `live.js` polling and `versionClient` (`api.js:39-46`). About −10 lines net, 0.7, 2.5 d.
- **Do it first: it is a bug and an unimplemented decision.**

### lab30

**L1. One `spread1d()`.**
- "Spread with minimum pitch, keep order, clamp" is written four times: `geom.js:54-55`, `routes.js:26-36`, `ports.js:20-25` and `channels.js:76-85`.
- These are 1D separation constraints (VPSC; WebCola's VPSC dates from 2019, so do not vendor it).
- About −40 nLOC, 0.6, 2.5 d.

**L2. PNG diff inside the headless page.** `sheet/compare.mjs:23-58` hand-writes a PNG decoder, CRC and encoder. Use `createImageBitmap` + `getImageData` over the CDP client we already have. About −80 nLOC, 0.7, 1 d.

**L3. One ViewState → render path instead of monkey patches.**
- `hats.js:93-94` reassigns `select`/`applyFocus`; `quicklook.js:64-67` chains `_af`/`_sel`/`_clr`/`_ac`; `paint.js` has `HATS_ON` branches.
- Fix: one `setView(patch)` plus ordered view hooks (observer). About −40 nLOC, 0.5, 2.5 d.

**L4. Card items as data.**
- `kinds.js` (17.4 KB) hard-codes per kind which items show at which level (e.g. `:84-87`).
- But CONTRACT.md:20 already specifies `PerspectiveSpec.cardItems`, and README:68 admits it is not applied. There are two sources of truth.
- Fix: an item catalogue plus a per-kind table, and `drawItem` (`cards.js:16-48`) becomes a renderer table. About −150 nLOC, 0.5, 2.5 d.

**L5. lit-html for the dynamic layers only.**
- Targets: `hats.js:62-74` (`syncCards`/`syncNote`, with manual enter and exit), `quicklook.js` (9.2 KB), and the lens panel (`lenses.js:50-67`).
- Keep the string paint of static band content.
- About −190 nLOC, 0.35, 2.5 d.

**L6. Track assignment.** Either make `channels.js` real left-edge/dogleg over a vertical-constraint graph, or drop it in favour of libavoid's nudging. Do not polish the hybrid. `assignChannels` (`channels.js:10-112`) is also over the 80-line function cap.

## 4. Keep (hand-written on purpose)

**Python**
- `check.py` CHECKS/LANDING: already a rule registry.
- `requires.py` + `paths.py`: compact, and no library has their semantics.
- The `removed.py` tombstone log: event sourcing would add code.
- `moves.detect`.
- `source.py` and `evidence.py`: use the shelf well.
- The snapshot fingerprint memo and its cycle guard.
- `near.py`, `verdict.py`: already one typed error hierarchy with exit codes 0-4; a2effect would break that contract.
- `constitution.py`, `kindtext`/`kindmap`, `inspect.py` (a versioned wire document).
- `settle.py`'s answer fold: already event-sourced.
- `owing.py`, `workcause.py`, `pages.py`.
- Built lines, stamping and receipts; the pytest-plugin stubs (ogy does not import pytest).
- `rounds.py`, `prek.py`, `render.py` (domain prose), `semdiff.py`, `history.py`.
- The justfile and `.blueprint`.

**Web**
- The ETag helper, `cache.py`'s lock discipline, `standing.py`, `sketch.py`.
- `router.js`, the search ranking, `graph/edges.js` (draws ELK's own section points), `graph/elk-layout.js`.
- `spotlight/highlight.js` (attributes plus a MutationObserver), `model/icons.js`.

**lab30**
- `wrap/wrap.js`: a minimum-raggedness DP, the Knuth-Plass-lite pattern, which is exactly what C6 needs.
- `bands.js`: already a two-threshold hysteresis state machine.
- `camera.js`.
- The band string paint.
- `paths.js` (hops, heads), `labels.js`.
- `defects.js` + `qa/inject`: semantic fault injection, done right.
- The `qa/c*.mjs` check registry, and the independent `qa/lib/geom.mjs` (CONTRACT §8: the harness never imports `src/`).
- `perspectives.js`, `LENS_IMPL`.

## 5. Shelf

**Existing packages we pin but underuse:**
- **verb-cli** is used only for `ServeOptions` (`cli.py:103,323`).
- **git-porcelain** typed verbs are bypassed (`hooks.py:52-55,66`).
- **pydantic** (not shelf, but the same story).

**Existing packages checked and rejected:**
- **path-pattern**: case-insensitive reverse match, and no reason given on a miss; `layout.locate` needs both.
- **any-versioned**: fits only `removed.yml format: 1` until a format 2.
- **page-tsv / mcp-result-wire**: they need pydantic returns; ogy returns CLI text.
- **mcp-arg-errors, a2effect**: add envelopes, remove nothing.
- **mcp-steps**: Gherkin-bound.
- **any-recorded-fixture**: 3 lines saved.
- **fts-query**: SQLite FTS5; `find` is an in-memory filter.
- **task-spec, beads-client**: no `bd` in `src/`. They become relevant once `ogy work` emits tracker items, per the owner's recent `work-to-tracker` decision.
- **http-cache**: a client-side store.
- **event-bus**: synchronous; the hub needs `call_soon_threadsafe`.
- **any-browser**: Python, `render(url)` only.
- **yaml-merge, any-frontmatter, any-json-doc, jsonl-log, json-match, partial-time, timefmt, any-path-glob**: not reimplemented here.

**Evolve (we are the second consumer, so the shape gets challenged):**

| ID | Package | Change | Removes from ogy | Confidence, cost |
|---|---|---|---|---|
| S1 | any-local-service + asgi-token-gate | A one-shot exchange code with a separate session cookie and CSRF checks; no server header; 0600 token file with symlink refusal. Already written up in `docs/serve-hardening.md:38-62`. | `boundary.py` 106, `serve.py:46-96`, about 45 lines of `token.py`: about 200 lines | 0.6, 2.5 d in the shelf. Other consumer: a2kay uses asgi-token-gate. |
| S2 | argparse-mcp | Options `errors_from=2`, `exclude={...}`, `require={"reply": ["round"]}` | `mcp_server._run` (`:74-84`), which repeats argparse-mcp's own SystemExit catch, and the schema patching at `:194-203`: about 20 lines | 0.6, 1 d |
| S3 | git-porcelain | Verbs `file_history(path, follow=True)`, `upstream(branch)`, `git_path`, `rev_parse`, `index_tree()` | Raw-call parsing in `since.py:52-60`, `target.py:59-64`, `affected.py:43,61-62`, `hooks.py:53,86`: about 25 lines | 0.6, 2.5 d. DEEP and STABLE (git semantics); a2kay and task-loop consume it. |
| S4 | verb-cli | Shared flags before the command (with `SUPPRESS`), `allow_abbrev=False`, plain store-true bools (not `--x/--no-x`), flag aliases | Most of `cli.py:30-282`'s parser plumbing: about 120 lines, though help prose moves to docstrings rather than disappearing | 0.35, 6 d. Changes the frozen MCP tool schema `tests/contracts/ogy.snapshot.json`, so it needs an owner decision. |

**New candidates (watch only, none ready to promote):**
- **any-tombstone**: `removed.py` is already written as "plain data in and out" (`removed.py:4-6`), but there is no second consumer.
- **any-yaml value tagging**: `inspection_values.py` (lossless tagged JSON for YAML values) could be promoted into any-yaml, whose only consumer is ogy.
- **any-board-shell (JS)**:
  - The contract the consumer would hold: `createRouter(routes, fallback)` (hash plus Back index), `connectEvents({onSnapshot, onConnection})` (SSE with poll fallback) and `createEmitter()`.
  - A second consumer exists: the iorlas-task-loop dashboard, `src/taskloop/dash/static`, 2345 lines, with its own hash router, EventSource client and `words.js`.
  - **Blocked:** the shelf is Python-only (`docs/missions/blueprint-multi-stack-contracts/design.md` D2: "Only Python is implemented"), and ogy's pieces have no JS tests.
- **any-orthogonal-route / any-board**: blocked for the same reason, and its only consumers are one lab and the production board, which uses ELK. If libavoid wins the spike, the reusable piece is the thin "ports, stubs, hops on libavoid" adapter. Reconsider when a second product needs it.

## 6. Dead code and data (delete classes, not patterns)

| ID | What | Size | Confidence |
|---|---|---|---|
| D1 | `static/view-contract.json`, served at `api.py:76`, listed at `boundary.py:62`, tested at `test_web.py:26,59`; no JS reads it (verified) | 3336 lines of data | 0.8 |
| D2 | lab30 `shots/`: 16 probe scripts and a second CDP client duplicating `qa/lib/cdp.mjs`. C1, C3, C4, C5, C7 and C15 cover the self-checks. Move the measured numbers that README:31-34 cites into `qa/results` first, and check that C4 covers `selfcheck2`. | about 745 nLOC | 0.8 |
| D3 | `view.py` + `viewpage.py` + `serve --out` (the CLI calls it legacy, `cli.py:101`) + `tests/test_view.py` | about 265 lines | 0.5 (owner) |
| D4 | Front-end dead store actions and fields (`state.js:4,11-12,19-45,53`) and dead `node.detail` fields (`adapt.js:26-43,68,73-74,82-83`) | about 65 lines | 0.9 |
| D5 | `/api/reply` (`answers.py:99-118`) and `/api/entry/{address}` (`api.py:48-56`): no board caller | about 30 lines + tests | 0.5 (owner may plan board review rounds) |
| D6 | lab30 stage ladder: standalones a, b and c (4411 generated lines, 670 KB), `HATS_ON` branches, the fallback `all` spec in `scene.js:5-10`. Conflicts with CONTRACT decision 12 (`--stage`). | 60 nLOC + 670 KB | 0.6 (owner) |
| D7 | `Snapshot.parent` (`snapshot.py:184-185`): no caller found | 2 lines | 0.6 |
| D8 | `Run.reads`: only `tests/test_commands.py:58,63` read it | about 15 lines | 0.5 |
| D9 | `vendor/lit-html.js`, **only if** the owner reverses F1 | 7 KB | (owner) |

**Asides, found along the way:**
- `bands.js:14` sets `minLast: 30*u`, but CONTRACT.md:70 and C3 say 22u.
- `route.js:57` writes a `window.__relax` global.
- The hash length `12` is defined three times (`fieldtypes.py:15`, `snapshot.py:20`, `evidence.py:26`).
- `choice.yml:13-18` and `timeout.yml:13-18` repeat the same requirements.

## 7. Ranking

Score = lines deleted × confidence ÷ days. The days are my normalisation across the four reviews: S = 1, M = 2.5, L = 6. Data and generated files are scored apart, because a JSON line is not a code line.

| Rank | ID | Candidate | Lines | Conf | Days | Score | Needs the owner |
|---|---|---|---|---|---|---|---|
| — | D1 | Delete `view-contract.json` | 3336 (data) | 0.8 | 0.5 | data | Checks the `shared-hints` reading |
| 1 | D2 | Delete lab30 `shots/` after folding its numbers into qa | 745 nLOC | 0.8 | 1 | 596 | — |
| 2 | D3 | Delete the legacy `serve --out` page | 265 | 0.5 | 1 | 133 | yes |
| 3 | D4 | Dead front-end store and adapter code | 65 | 0.9 | 1 | 59 | — |
| 4 | L2 | PNG diff in the headless page | 80 | 0.7 | 1 | 56 | — |
| 5 | P18 | One page lifecycle | 165 | 0.75 | 2.5 | 50 | — |
| 6 | S1 | Promote the browser boundary into the shelf | 200 | 0.6 | 2.5 | 48 | shelf write |
| 7 | F1 | lit-html across the board (as decided) | 500 | 0.5 | 6 | 42 | already decided |
| 8 | P5 | pydantic for `config.py` + the removed ledger | 62 | 0.72 | 1.25 | 36 | — |
| 9 | D6 | Collapse the lab30 stage ladder | 60 + 670 KB | 0.6 | 1 | 36 | yes |
| 10 | P7 | Reuse `graph.closure` | 25 | 0.7 | 0.5 | 35 | — |
| 11 | P17 | pydantic bodies + one error map in `answers.py` | 37 | 0.8 | 1 | 30 | — |
| 12 | L4 | Card items as data (`cardItems`) | 150 | 0.5 | 2.5 | 30 | — |
| 13 | T1+T2 | Test helpers into conftest + a sync MCP client fixture | 70 | 0.7 | 1.5 | 33 | — |
| 14 | L5 | lit-html for the lab30 dynamic layers | 190 | 0.35 | 2.5 | 27 | — |
| 15 | P19 | Emitter, keymap, shared words | 50 | 0.75 | 1.5 | 25 | — |
| 16 | P2 | One command table | 90 | 0.6 | 2.5 | 22 | — |
| 17 | P3 | One link graph per snapshot | 45 | 0.65 | 1.5 | 20 | — |
| 18 | P4 | Reply items parsed once | 25 | 0.75 | 1 | 19 | — |
| 19 | P16 | Generic wire rows | 30 | 0.6 | 1 | 18 | — |
| 20 | P8 | Role-field references in metadata | 30 | 0.55 | 1 | 17 | — |
| 21 | — | One clock, one lock (fixes `put.py:217`) | 18 | 0.9 | 1 | 16 | — |
| 22 | P1 | Typed hop AST (fixes the latent readers gap) | 35 | 0.7 | 1.5 | 16 | — |
| 23 | P14 | Git port on `Target` + one snapshot-at-commit | 55 | 0.65 | 2.5 | 14 | — |
| 24 | P2-core | Schema-directed fold | 70 | 0.5 | 2.5 | 14 | — |
| 25 | P6 | Decision identity map (O(n·d) to O(n)) | 15 | 0.85 | 1 | 13 | — |
| 26 | S2 | argparse-mcp options, upstream | 20 | 0.6 | 1 | 12 | shelf write |
| 27 | P9, P10 | Kind lints as validators; one KbPath parser | 50 | 0.5 | 2 | 12.5 | — |
| 28 | P15 | `init`/`doctor` desired state | 45 | 0.55 | 2.5 | 10 | — |
| 29 | L1, L3 | `spread1d`; ViewState path | 80 | 0.55 | 5 | 9 | — |
| 30 | — | lab30 routing: libavoid-js (400 × 0.4 / 6 = 27) or elkjs (750 × 0.25 / 6 = 31) | 400-750 | 0.25-0.4 | 6 | 27-31 | yes (vendored-libraries, decision 12) |
| 31 | S3 | git-porcelain verbs | 25 | 0.6 | 2.5 | 6 | shelf write |
| 32 | P12 | Versioned migration chain | 120 | 0.3 | 6 | 6 | yes |
| 33 | P11, S4 | Per-kind entry models; VerbCli | 180 | 0.35 | 9 | 7 | S4 yes |
| 34 | P13 | Unit of work | 60 | 0.45 | 6 | 4.5 | — |

## 8. Recommended order

The ranking above measures lines. The order below also weighs bugs, owner decisions that are already taken, and prerequisites:

1. **The push fix (P20) and the clock fix.** Two bugs, one of them an unimplemented owner decision.
2. **Free deletions:** D1, D4, D2, L2. Then put the owner questions D3, D5 and D6 to the owner through `ogy review` as proposed decisions.
3. **The lab30 router spike (1 day).**
   - First fix the `route.js:30` allocation, so the baseline is fair.
   - Then run libavoid-js 0.4.x and elkjs-with-ports against `route.js` on the synthetic set, measuring time, C8 and C9.
   - Record the result as a proposed decision. It decides whether L1, L6 and most of the router survive.
   - Do no lab30 pattern work (L3-L5) before it, and do not refactor production `views/flow*`, `views/map*` or `graph/*` (1050 lines) while lab30 is meant to replace them.
4. **Front-end structure:** P18, then F1 (lit-html) on top, then P19. P18 first, because it shrinks what F1 has to convert.
5. **Cheap Python pattern wins:** P5, P7, P17, P6, P4, P16, the T1/T2 test fixtures, the clock and lock.
6. **Structural Python:** P1, P3, P8, P2 (command table), P14, then P2-core (the fold).
7. **Shelf evolutions:** S1, S2, S3, each in a `../shelf-ogy` worktree per the shelf loop.
8. **Owner's decisions, larger:** P12 (migration chain), S4 (VerbCli), P13 (unit of work), P11.

## 9. Beads-ready items

Each item is a title, why, success criteria, and dependencies. Every item also requires `just check` green, as in the working agreement.

1. **Board follows agent calls by push, not poll.**
   - Why: decision `board-follows-agent-calls = push`; the inspection is never reloaded (`main.js:55`), so the waiting and owed facts vanish after an outside write (`area.js:79`).
   - Success:
     - The server publishes a `version` event on the spotlight hub (watchfiles in the lifespan; sse-starlette direct).
     - The client reloads the inspection and the standing facts on that event.
     - `live.js` polling and `versionClient` are removed.
     - A scenario writes through the CLI while a stream is open and sees the event.
   - Depends on: nothing.
2. **One injected clock and one write lock.**
   - Why: `put.py:217` ignores the injected `now`; `Clock` is defined twice; `run_remove` re-implements `writes.locked`.
   - Success: one `Clock` and one `utc_now`; `run_remove` uses `writes.locked`; a scenario with a fixed clock sees its timestamp in the dropped record.
   - Depends on: nothing.
3. **Delete `view-contract.json`.**
   - Why: 3336 lines served, read by nothing; the hints come from the kind files (`descriptor.js:9-25`).
   - Success: the file, `api.py:76`, `boundary.py:62` and its test references are gone, and the board renders unchanged.
   - Depends on: the owner confirms the `shared-hints` reading.
4. **Remove dead board store and adapter code.**
   - Why: D4.
   - Success: `state.js` keeps only what is dispatched; `adapt.js` drops the unread `detail` fields; `enrich` indexes with `Map.groupBy`.
   - Depends on: nothing.
5. **Delete lab30 `shots/` probes.**
   - Why: a second CDP client, and the probes are covered by the qa checks.
   - Success: the README numbers move to `qa/results`; `qa/run.mjs` passes; no file imports `shots/`.
   - Depends on: confirming C4 covers `selfcheck2`.
6. **PNG compare without a hand codec.**
   - Why: `sheet/compare.mjs:23-58`.
   - Success: the compare runs in the headless page; the output on the existing sheets is unchanged.
   - Depends on: nothing.
7. **lab30 router spike: libavoid-js and elkjs against `route.js`.**
   - Why: the router is about 1055 nLOC, has a measured scaling failure, and is a second home-made layout stack.
   - Success:
     - `route.js:30` reuses generation-stamped arrays.
     - Each candidate's time and C8/C9 results on the tool library and the synthetic set are recorded.
     - A proposed decision with options goes in through `ogy put`.
   - Depends on: nothing. It blocks items 14 and 15.
8. **One page lifecycle for board views.**
   - Why: P18.
   - Success: `ui/page.js`; every view uses it; `notice`, the crumb and `layer` helpers are written once; about 150 lines fewer.
   - Depends on: item 1 (live semantics).
9. **Board renders through lit-html, as decided.**
   - Why: decision `frontend-vendored-libraries = layout-and-render`; 0 imports today.
   - Success:
     - `h()` call sites are gone from the converted views, and so are the signature memos and generation counters.
     - The spotlight attributes still apply.
     - The first JS tests (the task-loop dashboard's node tests are a model) cover the converted views.
   - Depends on: item 8.
10. **pydantic for `config`, the removed-ledger envelope and answer bodies, plus one error map.**
    - Why: P5, P17.
    - Success: the hand validators in `removed.py:52-197`, `config.py:53-64` and `answers.py:37-65` are gone; refusal codes and the "unknown setting" text are kept; `removed.py` drops well under the cap.
    - Depends on: nothing.
11. **Typed hops, parsed once.**
    - Why: P1, and the latent readers gap.
    - Success: one `Hop` union and one `kind_step` used by `readers` and `owing`; a scenario where a readers path runs past `because` lists its readers.
    - Depends on: nothing.
12. **One link graph per snapshot.**
    - Why: P3.
    - Success: `graph.links_of/incoming`, `removal.refusals`, `evidencecheck._grounded` and `inspect._relations` read `LinkIndex`; no caller re-resolves the whole kb.
    - Depends on: item 11 (optional).
13. **One command table.**
    - Why: P2.
    - Success: one `VERBS` row per verb feeds the CLI handlers, the MCP annotations and `READS`; `tests/contracts/ogy.snapshot.json` is unchanged.
    - Depends on: nothing.
14. **Card items from `PerspectiveSpec.cardItems`.**
    - Why: L4; two sources of truth today.
    - Success: `kinds.js` per-kind item lists are replaced by the table; C1-C15 green; geometry hashes unchanged at `all`.
    - Depends on: item 7.
15. **One `spread1d` and one ViewState hook path in lab30.**
    - Why: L1, L3.
    - Success: the four spreads call one tested function; no monkey-patched `select`/`applyFocus`.
    - Depends on: item 7 (only if the hand router survives).
16. **Shelf: browser boundary into any-local-service.**
    - Why: S1, already requested in `docs/serve-hardening.md`.
    - Success: a new shelf tag; `boundary.py` and the `serve.py` overrides deleted from ogy; `test_web_boundary.py` green.
    - Depends on: the owner's word for a shelf write.
17. **Shelf: argparse-mcp error and schema options.**
    - Why: S2.
    - Success: `mcp_server._run` and the schema patching are gone; the tool snapshot is unchanged.
    - Depends on: a shelf write.
18. **Git through one port on `Target`, plus git-porcelain verbs.**
    - Why: P14, S3.
    - Success: no inline `RealRepo(` outside `target.py`; `hooks.py` uses `commit_tree`/`branch`; one `snapshots.at`.
    - Depends on: item 17's shelf worktree flow, for the new verbs.
19. **Test fixtures: shared helpers and a sync MCP client.**
    - Why: T1, T2.
    - Success: duplicated `files`, `next_event`, `tree` and `read` live in conftest; `mcp.call(tool, **args)` replaces 18 `asyncio.run(Client...)` blocks.
    - Depends on: nothing.
20. **Proposed decisions for the owner** (through `ogy put`, never acted on before an answer):
    - delete `serve --out` (D3);
    - drop `/api/reply` and `/api/entry` (D5);
    - lab30 builds stage D only (D6);
    - versioned migration chain (P12);
    - VerbCli with a schema change (S4);
    - unit of work for writes (P13).
