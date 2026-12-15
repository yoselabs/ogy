# E1 design (written 2026-02-03, before any run)

Question: does the value-mismatch gate stop the agent from storing a wrong quantity?
Arms: A = gate on; B = gate off. Same prompt, same invoices.
Scenarios: 4 invoices (S1-S4), each with one line where the photo is hard to read. 2 runs per scenario per arm: 8 runs per arm.
Primary outcome: run stored a wrong qty on the hard line (yes/no), scored by script against the invoice.
Rule: keep the gate if A has fewer wrong-qty runs than B.
Secondary: seconds per invoice.
- agreement.tsv: Mara (r1) and the vendor's judge, Claude Opus (r2), each labelled 30 past lots 'costly mistake' yes or no, blind to each other.
