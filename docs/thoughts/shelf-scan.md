# Shelf scan and review of recurring failures

Fix finding identity first. A new failure can disappear when a proposed option is compared with its parent (§4).
This is a static review of the December 13 workspace. v3 was changing during the scan.
The review trail is [the watchdog checkpoint](watchdog/ogy-checkpoint.md), especially runs 3–5 and phase 3 slices 1–4.
Historical green gates belong to those runs. No tests or evaluations ran for this report.

## 1. What belongs on the shelf

Paths below use V for src/ogy/v3, O for src/ogy, T for tests and S for the local shelf packages directory.
Bare Python module names after a prefix imply .py. Commas carry the same file forward.
Counts refer to the stated operation or definition, including multiple sites per file. A range counts once.

The local catalog describes capabilities. The consumer pins the relevant packages at blueprint-v0.43.0
except argparse-mcp-v0.1.0. Check the actual release before adoption. Keep the pyproject.toml bans on raw
processes, YAML, hashes, coverage, argparse internals and production run_git. A typed import alone still permits raw commands.
Each verdict separates complexity hidden (DEEP), contract maturity (STABLE) and net benefit (WINS).

### A. Repository and path contracts

**A1 · Evolve git-porcelain with an immutable commit reader.** Two complete discovery → commit → tree sequences,
V/snapshot:143–174 and V/observations:51–72. One shared replacement override V/snapshot:137–139.
Three mocks repeat the discovery command at T/test_v3_snapshot:88,138 and T/test_v3_observations:62.
The v1 comparison is O/source:54–61,99–132, where a revision and a subtree can be resolved separately.
Return a bound root, requested name, SHA and Tree. Preserve missing versus wrong object type and batch reads.
- DEEP yes. Discovery, lexical containment, peeling, replacement refs and blob modes interact.
- STABLE partly. RealRepo.commit and Tree exist. A distinct immutable read contract needs real Git tests.
- WINS yes. Removes both unpinned discovery commands and makes replacement policy apply to lazy blob reads too.

**A2 · Split inspection from checkout safety in git-porcelain (ogy-saye).** One workaround V/observations:43–45,
one two-case regression T/test_v3_observations:187. S/git-porcelain/src/git_porcelain/repo_paths.py:32
uses a normalized prefix match, so .github and .gitignore both match. Keep credential exclusions at V/observations:84 in ogy.
- DEEP yes. Path components, disguised .git names and filesystem aliases require different guarantees for reads and writes.
- STABLE partly. The prefix is intentional in the local docstring. Specify an inspection policy before changing shared defaults.
- WINS yes. Legitimate blobs remain inspectable without losing the stricter checkout barrier.

**A3 · Adopt git-porcelain commit lookup for four raw commit existence probes.**
O/target:70, O/moved:129, O/hooks:86, tools/ogy_beads.py:154. Use RealRepo.commit and catch MissingRevision
where absence is expected. Keep upstream selection, zero refs and tracker policy local.
- DEEP yes. Peeling, argument termination and failure mapping already live in real_read.py:130.
- STABLE yes for commit resolution. Characterize errors before replacing the quiet probes.
- WINS yes. Four spellings of rev-parse disappear and a failed command need no longer masquerade as an absent ref.

**A4 · Evolve git-porcelain with an index bound to its hook environment.** Two identical index path conversions
O/affected:39–40 and O/hooks:49–50. Consumers O/affected:57 and O/hooks:52–54.
One push adapter justfile:73–77 feeds O/hooks:70–86. Keep landing rules and ref selection in ogy.
- DEEP yes. A relative alternate index must survive a directory change and agree across diff and write-tree.
- STABLE partly. RealRepo.commit_tree exists, but the staged operation also needs explicit identity and parent handling.
- WINS yes if both operations share one index. A helper returning an environment dict alone saves little.

**A5 · Evolve git-porcelain.testing with a temporary repository.** 25 explicit run_git init calls with a branch,
T/conftest:163, T/test_web_standing:242, T/test_verdicts:32, T/test_toy_ontology:73, T/test_starter_card:29,
T/test_owing:66, T/test_init:114,182,200,212,241,259,271,282,293,303,319,334,354,376,384,
T/test_hooks:26,161, T/test_do_now:40 and T/test_capture:29.
Shared identity and commit builder T/conftest:118,155–158. Keep Kb.repo at T/conftest:72 and ontology fixtures local.
- DEEP yes. Own config isolation, identity, signing, branch, optional first commit and opt-in hooks.
- STABLE yes for existing testing.hermetic_env and apply_hermetic_env at testing.py:63,77. Add the builder over them.
- WINS yes. Replace repeated setup without losing empty, trunk, feature or hook-enabled scenarios.

**A6 · Keep the two archive preparations local for now.** evals/naming/prepare.sh:10–14 and
evals/naming/v2/prepare.sh:15–19 repeat root lookup, peeling, temporary directory, cleanup and extraction.
Candidate git-porcelain commit export. The shell gate at justfile:58 lists tracked files and needs a different operation.
- DEEP partly. Archive attributes and cleanup matter if these inputs must reproduce an exact revision.
- STABLE no. First specify archive semantics including export-ignore versus exact tree bytes.
- WINS no for introducing a Python bridge into two related shell fixtures. Share the shell preparation if both evolve.

**A7 · Adopt any-file.resolve_within for checkout paths.** Four resolved containment checks O/commands:171–175,236–239,
O/hookedit:51–54, O/source:154. Keep stdin, missing-file and refusal behavior at each boundary.
- DEEP yes. Absolute inputs and parent symlinks follow one root policy. It does not prevent a concurrent link swap.
- STABLE yes. S/any-file/src/any_file/_paths.py:9 accepts relative and absolute references.
- WINS yes across all four. Never apply filesystem resolution to paths in a historical tree.

A second shelf implementation has the A2 behavior. S/any-file/src/any_file/_repo_path.py:28,47 also rejects
.gitignore through the normalized prefix. Give both packages the same inspection vectors. Its secret_pattern
also includes .env.* (_names.py:38), so adopting it wholesale would change the example-file policy.
Replacement reads are a different issue. T/test_v3_observations:199–227 demonstrates ordinary Git semantics.
S/git-porcelain/src/git_porcelain/real_read.py:166–171 reads blobs, which can include symlink payloads.
That is a contract gap for inspection. V/observations:69 checks mode, V/snapshot:167–174 selects by suffix alone.
A committed link named like an entry could thus supply link text to YAML. No checkout traversal is required.

### B. Documents, commands and small repeated operations

**B1 · Evolve any-yaml with canonical replacement.** 60 test writes of write_text(any_yaml.dump(...)), including multiline calls.
- T/test_v3:78,179,256,333,362,439,461,462,482,483,494,519,567,577,579,580,608,611,672,684,686,703,707,721,726,754,780,783
- T/test_v3_checks:47,80,86,135,162,184,246,281,314,326,352
- T/test_v3_patches:24,29,34,58,184,211,228,281,296,313,335
- T/test_v3_snapshot:21,49,50,53 and T/test_v3_observations:40,207,212,241 and T/test_v3_findings:111,125.
- DEEP yes if the operation owns UTF-8, parent creation, atomic replacement and explicit overwrite semantics.
- STABLE partly. S/any-yaml/src/any_yaml/write.py:52 merges existing content. Preserve that default for authored documents.
- WINS yes. Fixtures can overwrite even malformed old bytes deterministically. Keep raw malformed-input fixtures explicit.

**B2 · Evolve any-yaml with a plain value reader.** One recursive narrowing function V/snapshot:69–77,
two UTF-8 load and narrow calls V/snapshot:91,107. Six direct load(read_text()) uses O/edit:31, O/removed_moves:20,
T/test_v3_checks:348, T/test_writes:275, T/test_toy_ontology:91, T/test_merge:146.
- DEEP yes. Reject non-text keys, recursive aliases and unsupported YAML scalars with a structural path.
- STABLE partly. load returns mutable objects and read freezes them. Keep plain values opt-in and v1 permissiveness explicit.
- WINS yes for v3. A file convenience alone has weak value. Never let a revision reader reopen a path.

**B3 · Evolve any-markdown with a GitHub document holding its outline.** Two find calls rebuilding rows
O/evidence:195 and V/observations:77, one heading listing O/evidence:201.
- DEEP yes. Duplicate slugs, heading boundaries and line spans are already owned by sections.py:75,107,203.
- STABLE yes for the outline. Distinguish heading lookup from generic find, which also accepts lines: ids.
- WINS modest. O/evidence:196 excludes level zero, v3 accepts any match. Test the intended distinction before reuse.

**B4 · Keep fingerprint inputs in ogy, retain content-digest.** Eleven explicit numeric length arguments,
12 at O/built:96, O/confirmed:55,56, O/decidedstamp:35 and 64 at O/inspect:227,229,253,
O/web/cache:94,108,110 and O/web/api:42.
- DEEP yes for canonicalization already on shelf. The facts included in a fingerprint belong to each consumer.
- STABLE yes. The default is 12 today. Persisted formats benefit from explicit lengths.
- WINS no for another hash type. Name local lengths by persisted format and preserve golden digests across upgrades.

**B5 · Strict argument parsing in ogy, potential verb-cli contract test.** Three roots O/cli:340–342, V/cli:30,
tools/ogy_beads.py:239. Three subparser construction sites O/cli:51 and V/cli:32,35.
- DEEP no for a parser wrapper. A recursive help and flag test is useful alongside verb-cli.testing.assert_help_tree.
- STABLE yes. parse_args alone accepts unique prefixes by default. The tracker parser lacks allow_abbrev=False.
- WINS yes locally. A misspelling such as --appl can select the write flag. Test parsing without invoking the tracker.

**B6 · Keep one local hook payload decoder.** Three blank-aware json.loads calls O/agenthooks:58,
O/hookedit:43 and O/hookowed:60. Potential any-agent extension if incoming hook events become its contract.
- DEEP no. These are three field selections after one JSON object check.
- STABLE partly. Distinct invalid-input behavior belongs to the handlers. any-json-doc manages files.
- WINS local only. Preserve empty prompt, absent paths and stop recursion handling separately.

### C. Graphs, diagnostics and units

**C1 · Promote any-graph from real traversals.** Eight v1 queue or stack walks O/graph:55, O/brief:58,
O/flowcheck:103, O/marks:98, O/done:109, O/lints:30, O/kindtracked:55, O/requires:141.
Three v3 traversals V/graph:43,122 and V/assignments:55. Three growth loops O/flowcheck:113,166 and V/data:94.
- DEEP yes. A graph can own reachability, deterministic witness paths and strongly connected components.
- STABLE yes for these algorithms. Keep neighbor generation, tie order and the all-inputs supply rule explicit.
- WINS yes for shared traversal and cycles. Begin with V/graph:40,117 and V/assignments:49. A generic BFS alone
  cannot implement conjunctive derivation. Compare against simple closure on small graphs before migrating other walks.

**C2 · Keep findings local.** Two Finding definitions O/model:180 and V/links:20, one loader record V/snapshot:31.
Potential any-diagnostic only for a shared location and rendering contract. a2effect targets process failures.
- DEEP yes for identity and repair routing, both coupled to ogy semantics.
- STABLE no. Options, obligations, review authority and snapshot context affect the shape.
- WINS no for extraction. Enforce completeness inside v3 without importing v1.

**C3 · Keep duration policy local.** One unit set V/data:30, two direct predicate calls V/data:66 and V/calls:18,
four indirect known_duration checks V/calls:99,122,124 and V/flows:99.
- DEEP partly. any-duration could represent positive finite amounts with units. timefmt renders and any-clock measures.
- STABLE no shared arithmetic contract. Calendar days and months lack a fixed conversion to elapsed seconds.
- WINS no for a package today. Parse once in ogy and keep parameter exactness separate from timer validity.


## 2. Prevent recurring bug classes

Status refers to the inspected v3 code. **Prevented** means a shared construction enforces the stated case.
**Partial** names both the guard and a remaining escape. **Open** means callers can still produce the failure.
Estimates include regression tests. S is up to half a day, M is roughly one to two days, L is several days
or coordinated shelf and consumer work. The examples of new failures below are static deductions to test.

### 1. Working tree or replacement content in revision reads · Partial · shelf and ogy · L

The reported bypasses are covered. V/snapshot:83,121–179 normalizes lexically, discovers from cwd, binds a commit
and disables replacements. V/observations:49–80 uses the same override. T/test_v3_snapshot:190,204,216,230,237
and T/test_v3_observations:115,141,176,200 cover the historical cases.
The duplicate discovery, mode difference in A1–A2 and ordinary v1 reads remain open.
Give only the reader a constructor for a committed file containing root-relative name, mode, SHA and bytes.
A worktree reader returns a separate type. Ban Git imports outside the v3 reader with an import-linter contract
like pyproject.toml:366–370. Vary cwd, links, deleted files and all three replacement kinds while holding the SHA fixed.
Require identical bytes or the same typed refusal. Include a repository whose name ends in a space, since both discovery calls strip it.

### 2. Hand-picked fields and diagnostic prose · Partial · ogy · M

V/links:127–212 walks declared shapes and diagnostic addresses. V/graph:82–114 uses those edges, including
one-way area ownership. T/test_v3:715 and T/test_v3_patches:27,304 exercise omissions and false connectivity.
Field meaning still depends on path spelling at V/data:56,88,90. A formatting change can lose a timer, writer or reader.
Compile each form in V/model:76–137 once into a field descriptor with target kinds, role, cardinality and scope.
Give Link the role and typed path. Use the same descriptors for validation and walking, replacing the separate form
switches at V/model:219 and V/links:175. Require a witness for every descriptor, including nested patches and lists.
Changing prose or the path renderer must leave edges and supply unchanged. An unclassified new form must fail the test.

### 3. A second checker for readiness or options · Prevented for ordinary checks · ogy · S

V/cli:43–56,88–105 filters the full result using V/graph:117–134. V/links:292–327 checks every projected
snapshot against its immediate parent, including unchanged entries. Keep option-local checks at V/links:268
limited to selection context and target shape. Replace manually repeated check registration with one iterable
of check functions adapted to snapshots. Pass the already computed baseline into recursion to avoid repeat inspection.
T/test_v3:627 and T/test_v3_checks:344 are starting oracles. Generate nested grants and disconnected failures.
Compare exact identities against an independently enumerated closure, then apply the category, hint and acceptance
rules for exit status. A subset assertion alone would allow an empty output. Test every displayed edge.

### 4. Colliding identities · Open for finding differences, partial for records · ogy · M

Disk IDs and local list IDs are checked at V/snapshot:94 and V/model:243–253. Projection checks repeat global
uniqueness at V/links:225–234. V/calls:26–56 qualifies call, obligation and result.
V/links:112–113 includes the field path in identity, yet V/flows:92,94 both emit C5a on the same flow with
no discriminator. A flow already missing a start can lose its description in a patch. The new C5a matches
the old identity and disappears at V/links:324. Two unexplained guards at V/flows:38 collide similarly.
Require a typed rule variant plus a structured occurrence path in each finding key. Leave prose and snapshot out.
Use that key for deduplication and differences, replacing the split between dataclass equality and identity.
Separately, reject repeated answer IDs before V/assignments:50 builds its dict. Index qualified subjects once
and reject duplicates before V/snapshot:45–56 overwrites them. Test collisions and independent rewording.
Avoid copying v1 O/trial:82–85, whose key includes the detail string.

### 5. Reapplying an option or skipping a rewrite · Prevented per branch, partial for changes · ogy · S

V/links:307–326 tracks (decision, option) on an immutable branch path, compares with the parent and reports
depth exhaustion. T/test_v3_patches:43,162,193,254 cover replacement, self-reference and parent differences.
Keep that branch-local state. A global visited set would suppress valid siblings.
The equality at V/links:310 uses Python containers, where true and 1 compare equal. V/assignments:105–112
already distinguishes literal types. Move that comparison to the value model and use it in both places.
Generate nested rewrites changing only type. Assert one application per key per branch and no inherited finding.

### 6. Unknown, absent and literal values · Partial · ogy · M

V/links:156–158 and V/graph:33 exclude the sentinel. V/reasons:28–30 requires an actual answer.
T/test_v3_patches:219 and T/test_v3_checks:254 cover the earlier failures. V/model:16 still returns the
same string for missing and unknown. V/model:237–240 admits unknown as a valid local ID.
Parse each field into missing, explicitly unknown or known at its schema boundary, keeping deletion null separate.
Only known references can construct graph vertices. Replace string defaults in V/graph:15–27 and selection reads.
Exercise absent picks, a real option named unknown, unknown reasons, literal prose and unknown destinations together.

### 7. Superseded fields still walked · Prevented for reviewed sets, partial across consumers · ogy · M

The slice 4 fix is present. V/assignments:68–102 filters by answer, target and path prefix before reconstructing
surviving sets. V/graph:104 consumes those sets. T/test_v3_assignments:98,154,182 cover partial replacement.
V/graph:90 still walks candidate options independently. V/calls:47–56, V/data:46–50 and V/reasons:28–30
read inline choices while V/assignments:27 can consume separate history. A supplied empty history is meaningful.
Expose one effective view per snapshot with surviving fields, answer provenance and conflicts. Give candidate
validation a separate explicit view. Replace ad hoc chosen-option scans in authority-sensitive checks.
Test a reviewed value also present in a candidate, empty history and a surviving sibling. Removing a displaced
reference must change no effective edge. A candidate can still incur its own projection finding.

### 8. Cycles erase values or manufacture proof · Prevented for reviewed cases · ogy plus any-graph · M

V/data:75–103 grows supply from writers or providers only when all inputs are supplied. V/reasons:22–38
and V/graph:51–75 use rooted reachability. V/assignments:49–75,124–138 reports cyclic supersession
and keeps prescriptions on internal edges. See T/test_v3_checks:65,168 and T/test_v3_assignments:231.
Replace repeated all-pairs reachability with strongly connected components computed once per effective view.
Keep precedence policy local. Generate self loops, overlapping cycles, disjoint field paths and a valid external
supersession. Permuting input must preserve conflicts. Adding an independent provider can only grow supply.

### 9. Missing metadata and wrong repair owner · Partial · ogy · M

V/cli:52 stamps ordinary findings. Loader, invalid readiness and recursion paths separately supply context
at V/cli:77,92 and V/links:317. T/test_v3_findings:65,144,152 and T/test_v3_snapshot:159,175 cover these paths.
V/links:30 defaults to a worktree context and V/links:40–101 spreads routing across multiple lookups.
Return unbound issues from checks. Only a snapshot-bound factory can produce a renderable finding.
Use an exhaustive code registry for category, responsible party policy and action, including answer-specific overrides.
Require every code to render at a revision and on failed resolution. A new unregistered code must fail immediately.

### 10. Invalid numbers or units count as timing · Prevented for timers · ogy · S

V/data:18–37 rejects blank or nonfinite exact values and excludes booleans, nonpositive durations and unknown
units for timers. T/test_v3_checks:269,276 exercise the split. Preserve the shared predicate in C3 as a
parsed duration value at use sites. Generate booleans, infinities, NaN, fractions, empty text and calendar units.
Require identical timer validity in C6a, call timing and escape analysis.


## Ranked top 10 by value per effort

Prefer a small change that prevents incorrect acceptance over a larger cleanup with comparable reach.
The rank discounts changes needing a shelf release and a consumer migration.

| Rank | Change | Size | Immediate payoff |
| --- | --- | --- | --- |
| 1 | Distinguish finding variants and occurrences (§4) | M | Stops silent loss of new failures during parent comparison |
| 2 | Refuse abbreviated tracker flags (B5) | S | Protects the write switch with one parser setting and a test |
| 3 | Compare rewritten options by literal type (§5) | S | Prevents a missed nested check using an existing comparator |
| 4 | Check committed file modes on both paths (A1) | S | Stops link payloads being treated as entry or base documents |
| 5 | Assert exact readiness results (§3) | S | Catches lost and invented edges across future checks |
| 6 | Carry typed link roles (§2) | M | Decouples timing and supply from presentation |
| 7 | Separate reviewed and candidate views (§7) | M | Prevents stale authority and conflicting dependency interpretations |
| 8 | Bind diagnostics to context and a complete registry (§9) | M | Makes metadata omissions visible on every error path |
| 9 | Give both shelf path checks the same inspection contract (A2) | M | Covers two implementations of the same overbroad rejection |
| 10 | Bind immutable inspection to git-porcelain (A1) | L | Retires duplicate discovery and prevents the next revision leak |

## Proposed beads

These are proposals only. Extend the existing ogy-saye scope where indicated. The first ten rows follow the ranking.

| Title | Acceptance criteria |
| --- | --- |
| Give each finding a stable rule variant and occurrence | A new missing description survives an existing start failure. Two missing guards survive separately. Rewording creates no delta. |
| Require full tracker flags | Parsing --appl and --tra exits 2 before any tracker call. Exact --apply parses and help remains read-only. |
| Compare nested rewrites by literal type | Replacing true with 1 under the same ID triggers a child check. An unchanged sibling and a self-patch produce no duplicate. |
| Gate historical YAML on regular blob modes | Entry and base symlinks and gitlinks fail before decoding. Both regular modes still work. A rejection includes the requested revision and SHA. |
| Test readiness against an independent closure | Generated nested grants, areas and unrelated defects yield exact expected identities and status. Removing an edge or returning no findings fails the test. |
| Classify references in the schema | Every declared form has a traversal witness. Changing field-path formatting leaves timer, read and write results unchanged. |
| Project effective answers once per snapshot | Assignments, grant use and effective edges agree on empty history, replacement and partial supersession. Candidate-only defects remain visible in projection checks. |
| Require context at diagnostic emission | Every registered code renders category, party, action and revision. Exercise load, claim, recursion and projection failures. Unknown codes fail the registry test. |
| Extend ogy-saye with shared path vectors | Both shelf readers accept .github and .gitignore, reject traversal and disguised .git components, and retain existing checkout restrictions. |
| Centralize immutable Git inspection | Both v3 clients use one shelf reader. Real Git tests vary commit, tree and blob replacements, linked targets and whitespace in the root. Direct Git imports outside the adapter fail. |
| Reject duplicate answer and subject identities | Duplicate IDs fail before indexing in loaded and projected inputs. Same local IDs in separate flows remain valid. |
| Parse absence and unknown separately | A missing pick cannot select a literal unknown option. Unknown references create no shared node. Null deletion and quoted prose round-trip. |
| Share graph traversal and cycle witnesses | Compare reachability and cyclic components with exhaustive small graphs. Every reported path uses real edges. Ungrounded cycles supply nothing under every permutation. |
| Isolate test repositories | Replace all 25 initializations. Empty repositories, alternate branches and enabled hooks pass with hostile synthetic global config and signing defaults. |
| Add canonical YAML replacement | Fresh and malformed destinations receive exactly the dumped bytes. Existing merge writes preserve comments. Migrate matching fixture calls with unchanged snapshots. |
| Add a plain YAML value reader | Reject cyclic aliases, non-text keys and unsupported scalars at a named path. Mutable and frozen legacy reads retain their contracts. |
| Bind hook operations to one index | A relative alternate index drives both affected-file detection and staged contents. The default index remains unchanged. |
| Use typed commit lookup and resolved checkout paths | Four probes distinguish missing refs from command failures. Four checkout guards refuse parent-link escapes and preserve stdin behavior. |

