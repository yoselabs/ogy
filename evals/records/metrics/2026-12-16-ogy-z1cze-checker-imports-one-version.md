### ogy-z1cze Checker imports and file-level import parsing made one each (2026-12-16)

Question: does moving twelve test imports to the defining modules and sharing the file-level
import reader lose any test? Primary metric: tests passing.

Before and after: 4736 of 4736 targeted tests pass; 15 files, +43/-33 lines; ruff and Pyrefly
clean. No ogy source file changed. No stochastic runs.
Verdict: adopt.
Record: ogy-z1cze.
