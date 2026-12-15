# Inventory: loyalty requirements store (as of 2026-12-01)

Parts of the Duarte Tea requirements store in `loyalty/`, for a panel review. Ids are stable; the type column is what a router reads. The inventory fixes scope and ids, not facts.

| id | part | type | where |
|---|---|---|---|
| I1 | "Points never expire. Ever." | owner intent | loyalty/OWNER.md |
| I2 | "A free drink at ten stamps. Any size, any drink" | owner intent | loyalty/OWNER.md |
| I3 | "Staff can't give stamps to themselves." | owner intent | loyalty/OWNER.md |
| I4 | "One tap, and they're back to the queue." | owner intent | loyalty/OWNER.md |
| K1 | requirement | record kind | loyalty/docs/README.md, req.py |
| K2 | decision | record kind | loyalty/docs/README.md, req.py |
| F1 | says (max 25 words) | field | loyalty/docs/README.md |
| F2 | rationale | field | loyalty/docs/README.md |
| F3 | status | field | loyalty/docs/README.md |
| F4 | refs | field | loyalty/docs/README.md |
| F5 | supersedes + reason | field | loyalty/docs/README.md |
| F6 | by | field | loyalty/docs/README.md |
| F7 | locked | field | loyalty/docs/README.md |
| F8 | rule | field | loyalty/docs/README.md |
| G1 | required fields (E1) | check | loyalty/req.py |
| G2 | refs exist (E2) | check | loyalty/req.py |
| G3 | missing status means approved | default | loyalty/req.py |
| G4 | supersede needs a reason (E4) | check | loyalty/req.py |
| G5 | decisions by the owner (E5) | check | loyalty/req.py |
| G6 | CI runs `req.py check` on push | check | loyalty/ci.sh |
| G7 | locked decisions refuse supersede (E7) | check | loyalty/req.py |
| G8 | says at most 25 words (E8) | check | loyalty/req.py |
| C1 | req.py add | command | loyalty/req.py |
| C2 | req.py check | command | loyalty/req.py |
| C3 | req.py brief | command | loyalty/req.py |
| C4 | req.py supersede | command | loyalty/req.py |
| D1 | docs/README.md | doc | loyalty/docs/README.md |
| D2 | brief/BRIEF.md | build brief | loyalty/brief/BRIEF.md |
| D3 | DEC-2 "Points expire after 12 months without a visit." | decision card | loyalty/reqs/DEC-2.json |
| V1 | five builds from one brief, answers table | eval | loyalty/builds/README.md |
