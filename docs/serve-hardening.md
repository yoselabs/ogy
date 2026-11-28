# Serve: locks, caches and the MCP contract

`ogy serve` reads the live worktree and refuses `--rev`. API reads acquire
`ProcessLock.acquire_exclusive` on the same `ogy.lock` path used by writers,
through `writes.reading`. HTTP MCP reads and review-round creation use that
same read boundary; tools that change entries already acquire the writer lock.
An overlapping write produces a refusal, including for a cached response, so a
refused trial write cannot escape through the board. The non-reentrant acquire
also excludes a writer in the same process. A non-Git directory has no writer.

One document is cached by the complete KB listing's blob ids and the ontology
files' content. This includes `removed.yml` and `built/`; the API version adds
this identity to the library inspection identity. ETags are per representation;
conditional requests still take the lock before returning 304.

`ogy serve` binds 127.0.0.1 only and has no authentication: no token, cookie, Host or Origin check
and no security headers. A security strategy will come later as a shelf package.

HTTP MCP schemas omit `repo`, `rev`, `ontology` and `file`. Both argument
validation and the runner refuse overrides. File input is unavailable over
HTTP; use inline records. Stdio schemas are unchanged; their file paths are now
confined to the repository, including symlink targets.
Tool calls are serialized across server instances, encompassing argparse-mcp's
process-wide stderr capture as well as ogy's capture.

Inspection schema 2 preserves authored mapping order. Dates, datetimes,
non-finite floats, binary, sets, non-string-keyed mappings and absence have
typed envelopes keyed by `\u0000ogy`. An authored mapping using that reserved
key is itself escaped as a mapping envelope, so it cannot impersonate metadata.
An authored `{absent: x}` stays authored data. Unsupported JSON shapes produce
reader findings. Invalid UTF-8 is decoded strictly and becomes a YAML finding.

## Shelf release requested

No shelf files were edited.

`argparse-mcp` also redirects stderr globally: evolve it to capture parser
failures without changing process stderr, then remove ogy's serialization seam.

