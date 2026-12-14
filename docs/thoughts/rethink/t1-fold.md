# T1 · Three applied changes to v3

Applied to [design-v3](design-v3.md) on 2026-12-14: option A in each section, per decisions
`software/ontology/decision/v3-parameter-line`, `software/ontology/decision/v3-cheap-detail-grant`
and `software/storage/decision/v3-entry-envelope`. Each blockquote preserves the replacement or insertion
text. Recommendations judge the resulting design independently of migration cost.

Astra's 52 T1 files stay frozen and unconverted: nothing reads them, and their refusal is the evidence.
Validation uses the frozen [T1 capture](../../../evals/T1-capture/README.md); the revised spec is untested as an agent eval.

**How to read the counts.** Each check starts again from the frozen [T1 delegate captures](../../../evals/T1-capture/README.md).
Count one file under each arm’s `entries/` once, including any surviving consumer that needs editing.
Count the four decision rows in Sol’s `owner-questions.md` and eight decision headings in Astra’s.
Sol also has four single-option observations outside that table. Neither the shop snapshots nor review preambles
are delegate questions. Counts are a paper application to the files, not a rerun of either model.

## 1 · Which literals belong in a parameter?

§2 currently says “Name the agreed quantity, setting default or closed set.” Would changing the literal
change what someone can demand of the product, or just how the product delivers it?

### A · Keep the values that define an obligation (recommended)

**Decided** — A parameter holds a value that defines a business obligation, including a value the owner still owes.

Replace the job of §2 `parameter.says` with

> Name the quantity, setting or closed set that defines a promise, entitlement, restriction or required response.

Insert after the §2 field dictionary

> Ask what would become wrong if the value changed while the same job still got done. Name the affected
> actor and the rule, input, outcome or deadline they rely on. If that depends on the exact value, use a
> parameter even if it occurs once or comes from configuration. Record an observed value with its source.
> Leave a missing value unknown. Neither establishes assent.
>
> Otherwise leave the literal in code or configuration. Keep relevant observed behavior and its source on
> the flow or decision. Keep any choice about permission, disclosure or cost explicit even when its
> implementation uses a replaceable model or provider list. Omit internal polling cycles from the flow
> when only the resulting behavior matters. Every modeled wait still owes timing under C5f.

### B · Keep observed configuration as well

**Decided** — Capture configurable defaults alongside policy values whenever a modeled behavior consumes them.

Replace the same §2 job with

> Name a policy value or a configurable default consumed by a modeled step, guard, timer or decision.
> Include model and effort defaults used for selection. Cite observed defaults and distinguish them from approved policy.
> Leave unused settings in configuration.

**Why A.** B makes it easy to inspect the exact routing setup, but a routine model upgrade would change the
requirements even when every commitment survives. A keeps a model name if the owner actually mandates that
model. The same test preserves the shop hold (five calendar days while three is pending) and the delegate
silence deadline (unknown). Neither the execution timeout of zero nor a five-second page startup wait answers it.

### T1 check · A

The README reports 22 Sol parameters. The files contain **20**, confirmed by the 10 routing defaults and
9 other observed parameters under C1c in Sol’s check, plus the unknown deadline. Astra has **15**.

| Arm | Parameters retained | Omitted | Surviving entries edited | Total touched | Questions changed |
|---|---|---:|---:|---:|---:|
| Sol | roles, quota-fallback, web-start-wait, follow-up-deadline | 16 | 3 | 19/54 | 0/4 |
| Astra | roles, providers, quota, brief-limit, field-limit, scope, startup, deadline | 7 | 7 | 14/52 | 0/8 |

I count accepted inputs and their limits, retry eligibility and default inspection scope as observable
restrictions. I keep the startup wait in both arms because Astra’s `flow/dispatch` withholds the requested
operation on silence. Its duration is observed only. I found no promise of a particular activity log size,
idle lifetime, refresh rate, provider priority or execution timeout. A promised retention limit would change that reading.

- Sol would omit seven model and three effort entries, provider-order, worker-timeout, activity-cap, web-idle,
  web-port and page-poll. Remove their uses from launch, worker and live-view.
- Astra would omit role-profiles, provider-profiles, order, activity-cap, port, idle and refresh.
  Update launch, worker, dispatch, open-page, idle-shutdown, live and decision/fallback.
  Describe shutdown when unused and refresh while open. Fold the internal poll into the snapshot action,
  preserving access checks on each refresh, stop and close. Keep startup’s silence branch and timer.
  Fallback still asks whether prior work may cross providers. Its reference to the default order disappears.

## 2 · What authority does the agent have before any specific grant?

[Cut sheet, answer 2](cut-sheet.md) — You said (paraphrased): agents decide cheap, defensible details
in their own name, subject to veto. Costly or unguessable gaps come to you.
§5 says “Within an explicit effective grant”. Both arms read that as requiring another owner action.

For either option replace §5 “Who answers a gap” with the following common paragraph followed by A or B.

> Only the owner decides silence duration (including indefinite waiting), expiry, permissions, disclosure,
> money, responsibility for results, acceptance of missing handling and other costly or unguessable choices.
> Doubt goes to the owner. No grant overrides these limits. Recover facts and existing reasons before
> asking. A lookup or a correction of a reference requires no policy answer.
>
> A cheap choice is easy to reverse without loss to anyone who relied on it. A defensible choice has a
> specific reason grounded in the task or existing practice. For each authorized choice, record the decision,
> alternatives, reason, agent identity, authority and answer. Show the choice and reason in read-back even
> after activation. The owner may veto through a reviewed switch, including rejection restoring the prior
> baseline. Append the event and preserve independent changes under the switch rules below.
> Otherwise propose only. Never self-grant, subdelegate, extend a grant to later area members, replace an
> owner answer or derive authority from replay. Recheck scope and conditions at activation.

### A · Give cheap, defensible details a standing grant (recommended)

**Decided** — Agents decide reversible, justified details by default, record their reasons and show each choice for owner veto.

> This section itself grants the agent authority for cheap, defensible details within the assignment.
> No separate grant event is needed. For example, put unanswered questions first in a report so the
> reader can act on them, provided nothing is hidden and no priority or execution order changes.
> Owner restrictions still bind. Display the exact decision and effects with the reason each test passes.
> Bind the applicable rule version and scope in the receipt. Refuse a missing basis or out-of-scope effect
> under R3. An agent choice cannot establish owner assent.

In §5 “Durable tool records” replace the type of `delegated` and the content of `authority`, respectively

> Grant event reference for explicit delegation, or the bound §5 rule version for default authority.
> Required for every agent answer.

> Owner path, effective grant fingerprints and reviewed scope, or default rule version, reviewed scope
> and justification for eligibility. Retain the rule text with the display.

### B · Confine the standing grant to presentation

**Decided** — Agents choose presentation by default and need an explicit grant for other cheap, defensible decisions.

> The assignment authorizes ordering and formatting its own report without a policy decision.
> Show the choice and reason with the report for owner veto. An answer in the base always requires an
> explicit effective grant covering that cheap, defensible choice.

**Why A.** B handles report order but repeats the extra permission step for equally harmless details
such as choosing an illustrative example. A follows answer 2 and makes the basis for an agent answer
inspectable under answer 3’s single binding. Ease of editing a sentence says nothing about the cost of relying on it.

### T1 check · A

| Arm | Existing entries changed | Owner questions reassigned | Reason |
|---|---:|---:|---|
| Sol | 0/54 | 0/4 | Result ownership, timing, late reconciliation and live access all affect rights or lost work. |
| Astra | 0/52 | 0/8 | Follow-up, silence, late results, access, writes, fallback, spend and uncertain stop all affect reliance or authority. |

Both review preambles would lose the blanket need for a grant. Sol’s report order is a positive example
outside the four cards. If made a durable choice it adds one agent decision and answer. Astra’s nearest
case, uncertain-stop, changes whether a user believes work has stopped. Keep the warning recommendation
with the owner. Sol’s four other observations establish no authority either. The files show a mistaken
reading of authority, but supply no measured reduction in owner questions.

## 3 · What does one saved entry look like?

§2 says “Address it as `kind/id` regardless of file or placement.” §8 shows `area/adoptions:`
as a YAML key. Is the address also the file’s outer key?

For either option insert after §2’s identity paragraph

> Store one YAML document per entry at `entries/<kind>/<id>.yml`. The path must match the stored
> identity. An area move changes placement only. Use the area’s bare id for placement, including on
> area entries. Keep nested ids and typed references as defined below. Refuse a mixed or alternative
> envelope, missing identity or placement, duplicate keys, path mismatch or repeated base-wide id with R1.
> A sibling of `entries/`, `base.yml`, contains only `format: ogy-v3` and `constitution: area/<id>`.
> If absent, use `ogy-v3` and `area/constitution`.

### A · Put identity and placement beside the authored fields (recommended)

**Decided** — Each entry file contains one mapping with explicit id, kind and area alongside its authored fields.

Append to the §2 insertion

> The root mapping contains `id`, `kind`, `area` and the authored fields. It has no outer address key.
> For example, `entries/area/adoptions.yml` contains
> `{id: adoptions, kind: area, area: adoptions, says: Placing animals in suitable homes.}`

Replace §8’s “The notation shows stable ids returned by the tool.” with

> This is a compact display of seven files. For each top-level `kind/id` key, save its body as a
> separate root mapping with `kind` and `id` from that key and `area: adoptions`. Leave nested keys
> such as option patch targets intact. The display itself is invalid as an entry file.

### B · Use the address as the sole outer key

**Decided** — Each entry file maps one typed address to a body containing placement and authored fields.

Append to the §2 insertion

> The root mapping has exactly one key, `<kind>/<id>`. Its value contains `area` and the authored fields.
> Do not repeat kind or id in that body. For example, `entries/area/adoptions.yml` contains
> `{area/adoptions: {area: adoptions, says: Placing animals in suitable homes.}}`

Replace the same §8 sentence with

> Each top-level key and its body represent a separate file. Add `area: adoptions` to each body.
> Only the combined display omits placement.

**Why A.** B makes an address easy to copy into a link. A lets a reader validate every file against
the same named fields and inspect placement without parsing a dynamic key. Both retain one identity
across moves. Supporting both would make every reader responsible for resolving two representations.

### T1 check · A

| Arm | Entry files rewritten | Questions changed | Other change |
|---|---:|---:|---|
| Sol | 0/54 | 0/4 | Existing base.yml already names area/constitution. |
| Astra | 52/52 | 0/8 | Supply base.yml with format ogy-v3 and constitution area/custody. |

Measured with [snapshot.py](../../../src/ogy/v3/snapshot.py) on the frozen directories. Sol loaded 54
with zero R1 errors. Astra returned 52 R1 errors. In memory, splitting each outer key and copying the
area memberships from [Astra’s check](../../../evals/T1-capture/astra/check.md) let all 52 pass
`read_entry` at their existing paths. This checks file shape only. No question or option changes meaning.

## Comparisons used in the recommendations

Opened each source. These analogies inform the options. The local examples determine the proposed limits.

| Source | What carries over | Where the analogy stops |
|---|---|---|
| [Twelve-Factor Config](https://12factor.net/config) · “vary between deploys” | A default can vary independently of the job. | Deployment location cannot tell us who owns a promise. |
| [Amazon on decisions](https://aws.amazon.com/executive-insights/content/how-amazon-defines-and-operationalizes-a-day-1-culture/) · “limited and reversible consequences” | Judge consequences before delegating. | Reversibility alone supplies neither a reason nor authority. |
| [Kubernetes objects](https://kubernetes.io/docs/concepts/overview/working-with-objects/kubernetes-objects/) · “kind” and “metadata” | A fixed field identifies the object type. | ogy already has permanent ids and separate area placement. |
