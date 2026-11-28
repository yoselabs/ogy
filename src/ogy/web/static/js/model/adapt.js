import { absent, descriptors, text } from "./descriptor.js";

export function locatorId(locator) {
  return `${locator.owner}#${encodeURIComponent(locator.field)}/${locator.index}`;
}

const fieldsOf = new WeakMap(); // a node's own fields, for the effects of the entry above it

function node(record) {
  const address = text(record.address) || null;
  const fields = record.fields;
  const id = address || locatorId(record.locator);
  const parent = text(record.parent) || null;
  const made = {
    ...fields,
    id,
    address,
    key: text(record.key) || (record.locator ? `${record.locator.field} ${record.locator.index + 1}` : id.split("/").at(-1)),
    kind: record.kind,
    layer: record.layer,
    area: record.layer ? `${record.layer}/${record.area}` : record.area,
    parent,
    top: parent === null,
    title: text(record.title),
    says: text(record.sentence),
    when: text(fields.when?.text),
    fx: [],
  };
  fieldsOf.set(made, fields);
  return made;
}

function relations(document) {
  return document.relations.map((relation, index) => ({
    id: `relation:${index}`,
    s: typeof relation.source === "string" ? relation.source : locatorId(relation.source),
    t: text(relation.target) || null,
    f: relation.field,
    value: relation.value,
    source: relation.witness,
    unresolved: absent(relation.target) ? relation.target : null,
  }));
}

function enrich(nodes, edges) {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  for (const n of nodes) {
    n.fx = nodes
      .filter((part) => part.parent === n.id && part.kind === "effect")
      .map((part) => ({ ...fieldsOf.get(part), onid: edges.find((edge) => edge.s === part.id && edge.f === "on")?.t || null }));
  }
  return byId;
}

export function adapt(document) {
  if (document.schema !== 2) throw new Error(`Unsupported inspection version: ${document.schema}`);
  const vocabulary = descriptors(document.ontology);
  const nodes = [...document.entries, ...document.parts].map(node);
  const edges = relations(document);
  const byId = enrich(nodes, edges);
  return { nodes, edges, byId, vocabulary, snapshot: document.snapshot, source: document };
}
