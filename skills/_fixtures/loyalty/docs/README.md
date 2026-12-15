# Writing requirements

Records live in `reqs/`, one JSON file per record. Write them with the tool, never by hand:

    python3 req.py add path/to/new.json      # validate and store a record
    python3 req.py check                     # validate every stored record (CI runs this)
    python3 req.py supersede OLD --by NEW    # mark NEW as replacing OLD
    python3 req.py brief                     # write brief/BRIEF.md for the builder

## Fields

| field | required | meaning |
|---|---|---|
| id | yes | REQ-n or DEC-n |
| kind | yes | requirement or decision |
| says | yes | the requirement in one sentence, at most 25 words |
| rationale | yes | why the owner wants it, in her words |
| status | no | draft or approved |
| refs | no | ids this record depends on |
| rule | no | a checkable condition, for requirements a builder must enforce |
| by | decisions | who decided; decisions are the owner's |
| date | decisions | when |
| supersedes | no | the decision this one replaces; needs `reason` |
| locked | no | true on decisions the owner has closed |

A decision the owner made is locked. Only she can reopen it.
