// The documents the area board is pointed at, by data set (used by lab30-adapter.ts; no check is edited):
//   tool       the committed tool-library documents of ui/tests/fixtures
//   real       this repository's own knowledge base, as `ogy serve` sends it (generated once with `uv run python` into QA_TMP)
//   synthetic  docs/design/board/labs/lab30/data/synthetic.json (the lab's 300-card set), turned into an inspection (schema 2)
//              and a standing document; the ontology block is the tool library's
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(import.meta.dirname, '../../../..');
const fixtures = path.join(root, 'ui/tests/fixtures');
const ABSENT = '\u0000ogy';
const absent = (value: string) => ({ [ABSENT]: { type: 'absent', value } });

function read(name: string) { return fs.readFileSync(path.join(fixtures, name), 'utf8'); }

export function toolDocuments() {
  return { inspection: read('tool-library.inspection.json'), standing: read('tool-library.standing.json') };
}

export function realDocuments(tmp: string) {
  const dir = path.join(tmp, 'ogyui');
  const files = [path.join(dir, 'real.inspection.json'), path.join(dir, 'real.standing.json')];
  if (!files.every((file) => fs.existsSync(file))) {
    fs.mkdirSync(dir, { recursive: true });
    const script = path.join(dir, 'gen_real.py');
    fs.writeFileSync(script, GEN_REAL);
    const run = spawnSync('uv', ['run', 'python', script, root, dir], { cwd: root, encoding: 'utf8' });
    if (run.status !== 0) throw new Error(`could not read the real knowledge base: ${run.stderr}`);
  }
  return { inspection: fs.readFileSync(files[0] as string), standing: fs.readFileSync(files[1] as string) };
}

const GEN_REAL = `import json, sys
from pathlib import Path
from starlette.testclient import TestClient
from ogy.target import Target
from ogy.web.serve import application
repo, out = Path(sys.argv[1]), Path(sys.argv[2])
with TestClient(application(Target(repo)), base_url="http://127.0.0.1:8123") as c:
    i, s = c.get("/api/inspection").json(), c.get("/api/standing").json()
(out / "real.inspection.json").write_text(json.dumps(i))
(out / "real.standing.json").write_text(json.dumps(s))
`;

function placeOf(area: string) {
  if (area === 'constitution') return { layer: '', area: 'constitution' };
  const [layer = '', name = ''] = area.split('/');
  return { layer, area: name };
}

const SKIP = new Set(['id', 'kind', 'key', 'area', 'layer', 'parent', 'top', 'fx', 'says']);

export function syntheticDocuments() {
  const set = JSON.parse(fs.readFileSync(path.join(root, 'docs/design/board/labs/lab30/data/synthetic.json'), 'utf8'));
  const tool = JSON.parse(read('tool-library.inspection.json'));
  const nodes: any[] = [...set.D.nodes, ...set.XN];
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const fieldsOf = new Map<string, Record<string, any>>();
  const relations: any[] = [];
  const add = (id: string, field: string, target: string) => {
    const owner: Record<string, any> = fieldsOf.get(id) ?? fieldsOf.set(id, {}).get(id)!;
    const list = (owner[field] ??= []);
    list.push(target);
    relations.push({ direction: 'outgoing', field, owner: id, path: [field, list.length - 1], source: id, target, value: target, witness: { owner: id, path: [field, list.length - 1] } });
  };
  for (const edge of [...set.D.edges, ...set.XE]) if (byId.has(edge.s) && byId.has(edge.t)) add(edge.s, edge.f, edge.t);
  const single = new Set(['then', 'actor', 'start', 'when', 'on', 'to', 'from', 'default', 'for', 'chose', 'schedule']);
  const entries = [];
  const parts: any[] = [];
  for (const node of nodes) {
    if (node.kind === 'area' && node.area !== 'constitution') { /* kept: an area entry */ }
    const place = placeOf(node.area);
    const fields: Record<string, any> = { says: node.says || node.key };
    for (const [name, value] of Object.entries(node)) if (!SKIP.has(name) && value !== null && value !== undefined && !(Array.isArray(value) && !value.length)) fields[name] = value;
    for (const [name, list] of Object.entries<any[]>(fieldsOf.get(node.id) ?? {})) fields[name] = single.has(name) ? list[0] : list;
    if (node.kind === 'workflow' && !fields.start) {
      const first = nodes.find((other) => other.parent === node.id && other.kind === 'step');
      if (first) fields.start = first.key;
    }
    entries.push({
      absent_fields: {}, address: node.id, area: place.area, fields, key: node.key, kind: node.kind, layer: place.layer,
      parent: node.parent ?? absent('root-entry'), sentence: node.says || node.key, sentence_field: 'says',
      source: { line: absent('not-in-snapshot'), path: `${node.id}.yml` }, title: absent('unset'),
    });
    (node.fx ?? []).forEach((effect: any, index: number) => {
      const on = byId.has(effect.onid) ? effect.onid : [...byId.keys()].find((id) => id.endsWith(`/${effect.on}`));
      parts.push({
        absent_fields: {}, address: absent('unaddressable-part'), area: place.area, fields: { do: effect.do, ...(on ? { on } : {}) }, key: absent('unkeyed-part'), kind: 'effect',
        layer: place.layer, locator: { field: 'effects', index, owner: node.id }, parent: node.id, sentence: absent('not-declared'), sentence_field: absent('not-declared'),
        source: { line: absent('not-in-snapshot'), path: `${node.id}.yml` }, title: absent('unset'),
      });
      if (on) relations.push({ direction: 'outgoing', field: 'on', owner: node.id, path: ['effects', index, 'on'], source: { field: 'effects', index, owner: node.id }, target: on, value: on, witness: { owner: node.id, path: ['effects', index, 'on'] } });
    });
  }
  const version = 'synthetic-30';
  const inspection = {
    absent: tool.absent, entries, findings: [], ontology: tool.ontology, parts, relations, request: { layer: null }, schema: 2,
    snapshot: { content: version, ontology: tool.snapshot.ontology, revision: absent('not-in-snapshot'), tree: absent('not-in-snapshot'), version },
  };
  const areas: Record<string, any> = {};
  const decisions: Record<string, any> = {};
  const entriesStanding: Record<string, any> = {};
  const work = [];
  for (const entry of entries) {
    const extra = set.X[entry.address] ?? {};
    const place = entry.layer ? `${entry.layer}/${entry.area}` : 'constitution';
    const tally = (areas[place] ??= { ai: 0, answered: 0, changed: 0, code: 0, docs: 0, questions: 0, you: 0 });
    if (extra.status === 'changed') tally.changed += 1;
    if (extra.status === 'open') tally.questions += 1;
    entriesStanding[entry.address] = { changed: extra.status === 'changed', source: entry.layer === 'software' ? 'code' : 'ai' };
    if (extra.work) work.push({ address: entry.address, cause: 'unbuilt', text: '' });
    if (entry.kind === 'decision') decisions[entry.address] = { status: extra.status === 'open' ? 'waiting' : 'answered', options: {} };
  }
  const waiting = Object.values(decisions).filter((item: any) => item.status === 'waiting').length;
  const standing = {
    areas, computed: true, decisions, dropped: [], entries: entriesStanding, repository: 'synthetic', revision: 'worktree', version, work,
    totals: { changed: 0, dropped: 0, findings: 0, owed: work.length, unagreed: 0, waiting },
  };
  return { inspection: JSON.stringify(inspection), standing: JSON.stringify(standing) };
}
