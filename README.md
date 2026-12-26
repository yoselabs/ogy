# ogy

A requirements ontology as one product: a checked YAML knowledge base, the `ogy` library and CLI, a capture skill for
AI agents, and the eval suite that tests every change to them.

| Part | Holds | Where |
|---|---|---|
| Ontology | the shapes: kinds, decisions, reasons, flows, answers and their history | [design-v3](docs/thoughts/rethink/design-v3.md); `ogy show --view schema all` prints every kind |
| Library and CLI | read a base from Git or the worktree; check, show, find, put, review, answer | `src/ogy` |
| Skills | `elicit` (generic: find gaps, derive, ask the fewest questions with a recommended answer each, read back) `ogy-capture` (words, docs or code into entries, hazard pass, uses `elicit`) `panel` (runs expert roles blind over an inventory and merges them by item id) and its six roles `adversary`, `builder-agent-advocate`, `experimental-scientist`, `intent-engineer`, `language-designer`, `minimalist-architect` | [skills/elicit](skills/elicit/SKILL.md), [skills/ogy-capture](skills/ogy-capture/SKILL.md), [skills/panel](skills/panel/SKILL.md) (roles beside it in `skills/`); a Claude plugin (`.claude-plugin/plugin.json`), listed in iorlas-marketplace |
| Eval suite | protocol, what every metric told us, every eval run | [evals/](evals/README.md): [metrics](evals/metrics.md), [ledger](evals/ledger.md) |
| Research | consults and probes behind the design | [docs/consults](https://github.com/yoselabs/ogy/blob/979df808f576/docs/consults), [docs/probes](https://github.com/yoselabs/ogy/blob/979df808f576/docs/probes) |
| v1 retirement | what v1 was and where each job went | [v1 retirement inventory](docs/thoughts/v1-retirement.md), [switch plan](docs/thoughts/switch-plan.md) |

## Use

A knowledge base is a folder `docs/kb/` with `base.yml` (format and constitution) beside `entries/<kind>/<id>.yml`
and `entries/history/` (the answer events). Change it only through ogy, never by hand. The CLI is `ogy` (`just ogy` in
this checkout); `ogy mcp` serves the same verbs as MCP tools over stdio. Every verb takes `--repo` and `--rev` (default: the
worktree) and a base directory.

| Verb | Does |
|---|---|
| `check <base> [--since <revision>]` | every finding and the work left (holes, waiting, repairs); exit 1 on a history fork (a clash of two merged branches, so the commit hook and the gate stop it), 3 on a malformed base, else 0; reading verbs work on a forked base. Branches that changed different fields of one entry are no fork: both changes stand. `--since` reports only findings that revision did not have, counts the older ones as backlog, and exits 1 on a new blocking finding |
| `show [--view entry\|context\|schema\|impact\|diff\|readback] [target] <base>` | one entry, the constitution and glossary with work counts, a kind's fields with a real example, reasons and reverse impact (for a decision, who each answer would ask again; `--option` names them), a diff against a revision, or the owner's answers read back |
| `find <base> <words>` | search live and removed entries; search before you propose |
| `put <base> --file batch.json [--preview]` | create, patch, move (to another area, or to a new id) and withdraw entries in one checked batch, written whole or not at all (`--preview` also lists each answered card the batch would reopen and the member that does it); a patch names the `seen` fingerprint it read; a batch that creates a decision also names similar ones that only the remote's main branch has |
| `review <base> [--cards decision/id ...]` | the answered decisions to confirm and why, then the open decision cards with their display fingerprint |
| `answer <base> <decision> [<option>] --seen <fingerprint> --said <line> --where <session>` | record the owner's choice with a one-line paraphrase; with `--by owner` the person's name is recorded from Git's `user.name`, or `--name` (never an email address), and shown in place of `owner`; `--delegated <event>` for an agent under a grant, `--until <date or time>` to postpone (at most two days ahead; only then may the option be left out), `--note` for a hedge; first looks at the remote's main branch (fetching only its remote-tracking ref) and saves nothing when main holds an answer to the decision that this copy lacks |
| `resolve <base> <target> --keep <event> --seen <fingerprint> --said <line> --by owner` | end a history fork by the owner's choice of line: a competing answer or put line is set aside (stored, uncounted) and every connected entry settles in the one event; writes each entry from the kept line, and a card whose only answer was on the discarded line opens again (the answer stays stored, set aside); refuses a stale `--seen`, a withdrawal or move on the discarded line, a discarded change to an entry outside the clash, an entry file holding a value neither line recorded, and a choice that would drop an edit no kept change disputes (undo the merge in Git and make that change again on top); prints each set-aside answer, each value that changed and each earlier settlement it overturns; clashes that share events settle together when none of them shows all the others |
| `locks prune [--dry-run]` | remove old unheld lock files (default minimum age: one day; CLI only, no `--repo` or `--rev`) |

Read [docs/thoughts/v3-capture-quickstart.md](docs/thoughts/v3-capture-quickstart.md) for a worked capture, and
[skills/ogy-capture](skills/ogy-capture/SKILL.md) for how an agent captures. Stop older ogy binaries before the first
`locks prune`.

## Where the code lives

ogy holds business logic: kinds, checks, decisions, answers and their history. Technical details live in [shelf](https://github.com/yoselabs/shelf) packages: Git access (`git-porcelain`), YAML (`any-yaml`), hashes (`content-digest`), the CLI and MCP tools from one declaration per verb (`verbs` and `verb-cli` on FastMCP 3), atomic writes (`atomic-io`) and the write lock (`process-lock`). `test-reach` is a dev dependency with pytest. The banned-api table in `pyproject.toml` bans the raw libraries in `src`.

## Develop

`just install`, then `just check` and `just test`. `just ogy <args>` runs the CLI from this checkout.

## What goes where

Ask: **would a different capture flow still need it?**
- If yes, it is a shape: the ontology.
- If it is how an agent works, it is the skill: question budget, ranking, read-aloud test, hazard questions.
- If a machine can decide it, it is a checker lint.

Elicitation is split across these three parts:
- the ontology holds its data: `decision` entries, `?open {decision}` and paraphrases of what the owner said;
- the skill holds its procedure: find, derive, group, ask at most 7, read back;
- the checker computes the queue: which slots wait on which decision, and their ranks.

A change to the ontology or the skill names its eval in [evals/records/ledger/](evals/records/ledger), or is marked untested.

## Origin

Extracted on 2026-11-17 from task-loop (`claude/nice-tu-f34e2d`, epic tl-8bh9.14.172). This folder is a Git repository;
the 7 commits of `src/ogy` history from task-loop are in its history. Tasks are in this folder's bd tracker (epic
`ogy-yy9`). task-loop holds no ogy code.
