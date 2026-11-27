// node --test. The injection cases mutate clones of the spec tables from outside the module
// and assert that C14 fails, naming the link and the rule; the clean tables must pass.
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { checkAllHats, checkC14, linkKey } from './c14.mjs'
import model from './fixture.mjs'
import { FIELDS, HATS, KINDS, SPECS } from './perspectives.js'

const clone = () => structuredClone(SPECS)
const fails = (res, rule, pred = () => true) => res.violations.some((v) => v.rule === rule && pred(v))

test('fixture exercises every field word and every kind', () => {
  assert.deepEqual([...new Set(model.edges.map((x) => x.f))].sort(), [...FIELDS].sort())
  assert.deepEqual([...new Set(model.nodes.map((x) => x.kind))].sort(), [...KINDS].sort())
})

test('clean tables pass for every hat, at every band', () => {
  for (const band of ['names', 'map', 'flow', 'detail']) {
    const res = checkAllHats(model, SPECS, { band })
    assert.ok(res.ok, JSON.stringify(res.violations))
  }
})

test('every link lands exactly once: counts add up to the links', () => {
  for (const r of checkAllHats(model).results) {
    const c = r.counts
    assert.equal(c.arrow + c.rollup + c.chip + c.quicklook + c.inner + c.exempt, r.links)
  }
})

test('inner links are exempt below flow and counted at flow and detail', () => {
  const names = checkC14(model, SPECS.business, { band: 'names' })
  const flow = checkC14(model, SPECS.business, { band: 'flow' })
  assert.equal(names.counts.inner, 0)
  assert.equal(names.counts.exempt, 2)
  assert.equal(flow.counts.inner, 2)
})

test('hats differ: business shows no software arrow, design does', () => {
  assert.equal(SPECS.business.links.performs, 'chip')
  assert.equal(SPECS.design.links.performs, 'arrow')
  assert.ok(checkC14(model, SPECS.business).counts.arrow < checkC14(model, SPECS.design).counts.arrow)
  assert.equal(SPECS.business.layout, 'product')
  assert.equal(SPECS.design.layout, 'joined')
})

test('injection: dropping a field from each hat fails C14 and names the link', () => {
  for (const hat of HATS) {
    for (const field of ['serves', 'then', 'chose', 'realizes']) {
      const specs = clone()
      delete specs[hat].links[field]
      const res = checkC14(model, specs[hat], { hat })
      assert.equal(res.ok, false, `${hat} without ${field}`)
      const hit = model.edges.filter((x) => x.f === field).map(linkKey)
      assert.ok(fails(res, 'no-landing', (v) => hit.includes(v.key)), `${hat}/${field}: ${JSON.stringify(res.violations)}`)
    }
  }
})

test('injection: dropping any one field word of any hat fails', () => {
  for (const hat of HATS)
    for (const field of FIELDS) {
      const specs = clone()
      delete specs[hat].links[field]
      assert.equal(checkC14(model, specs[hat], { hat }).ok, false, `${hat}/${field}`)
    }
})

test('injection: a link in two modes fails as two landings', () => {
  const specs = clone()
  specs.design.links.serves = ['arrow', 'chip']
  const res = checkC14(model, specs.design)
  assert.ok(fails(res, 'two-landings', (v) => v.key.includes('>serves>')))
})

test('injection: an unknown landing word and a null entry fail', () => {
  const specs = clone()
  specs.build.links.uses = 'badge'
  specs.build.links.performs = null
  const res = checkC14(model, specs.build)
  assert.ok(fails(res, 'unknown-mode'))
  assert.ok(fails(res, 'spec-link-mode'))
  assert.ok(res.violations.some((v) => v.key?.includes('>performs>') || v.rule === 'spec-link-mode'))
  assert.equal(res.ok, false)
})

test('injection: a kind removed from the spec fails for the links that touch it', () => {
  const specs = clone()
  delete specs.design.kinds.handler
  const res = checkC14(model, specs.design)
  assert.ok(fails(res, 'unknown-kind', (v) => v.key.includes('handler/lend')))
})

test('injection: a roll-up inside one card and an inner link across cards fail', () => {
  const specs = clone()
  specs.design.links.then = 'rollup'
  assert.ok(fails(checkC14(model, specs.design), 'rollup-inside-card'))
  const s2 = clone()
  s2.design.links.calls = 'inner'
  assert.ok(fails(checkC14(model, s2.design), 'inner-across-cards'))
})

test('injection: a link whose end is missing from the model is reported, not skipped', () => {
  const broken = { nodes: model.nodes.filter((x) => !x.id.endsWith('handler/lend')), edges: model.edges }
  assert.ok(fails(checkC14(broken, SPECS.design), 'dangling-end'))
})

test('injection: a new field word in the data that no table knows fails every hat', () => {
  const grown = { nodes: model.nodes, edges: [...model.edges, { s: model.nodes[3].id, f: 'ships_with', t: model.nodes[4].id }] }
  const res = checkAllHats(grown)
  assert.equal(res.results.filter((r) => !r.ok).length, HATS.length)
  assert.ok(res.violations.every((v) => v.rule === 'no-landing' && v.key.includes('ships_with')))
})

test('injection: a broken spec shell (layout, lens, hat name, missing hat) fails', () => {
  const specs = clone()
  specs.business.layout = 'grid'
  specs.design.lenses.push('mood')
  specs.build.hat = 'builder'
  delete specs.operate
  const res = checkAllHats(model, specs)
  for (const rule of ['spec-layout', 'spec-lens', 'spec-hat', 'no-spec']) assert.ok(fails(res, rule), rule)
})
