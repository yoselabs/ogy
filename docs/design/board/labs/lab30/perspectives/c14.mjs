// C14, nothing lost: per hat, every model link lands in exactly one of
// arrow, roll-up, chip, quick-look line (and `inner` inside a frame at flow and detail).
// Reads the spec as given (never trusts it): a missing, doubled or unknown entry is a violation.
// Model shape: {nodes:[{id,kind,layer,parent,top}], edges:[{s,t,f}]}; link key `from>field>to`.
import { FIELDS, HATS, KIND_MODES, LAYOUTS, LENSES, LINK_MODES, SPECS } from './perspectives.js'

export const linkKey = (e) => `${e.s}>${e.f}>${e.t}`
const DRAWN_BANDS = new Set(['flow', 'detail'])
const modesOf = (v) => (Array.isArray(v) ? v : v === undefined ? [] : [v])

function kindModeOf(spec, node) {
  const byLayer = spec.layerKinds?.[node.layer]?.[node.kind]
  return byLayer ?? spec.kinds?.[node.kind]
}

function cardOf(byId, node) {
  let n = node
  for (let i = 0; i < 50 && n; i++) {
    if (n.top) return n.id
    n = n.parent ? byId[n.parent] : null
  }
  return null
}

function specProblems(spec, hat) {
  const bad = []
  const add = (rule, detail) => bad.push({ hat, key: null, rule, detail })
  if (spec.hat !== hat) add('spec-hat', `spec says ${spec.hat}`)
  if (!LAYOUTS.includes(spec.layout)) add('spec-layout', String(spec.layout))
  for (const l of spec.lenses ?? []) if (!LENSES.includes(l)) add('spec-lens', l)
  for (const l of spec.lenses ?? []) if (!spec.lensEffect?.[l]) add('spec-lens-effect', `no effect for ${l}`)
  for (const [k, v] of Object.entries(spec.kinds ?? {})) if (!KIND_MODES.includes(v)) add('spec-kind-mode', `${k}=${v}`)
  for (const [f, v] of Object.entries(spec.links ?? {})) {
    if (!FIELDS.includes(f)) add('spec-unknown-field', f)
    if (Array.isArray(v) ? false : !LINK_MODES.includes(v)) add('spec-link-mode', `${f}=${v}`)
  }
  return bad
}

// Where one link lands in one hat and band. `modes` is what the spec literally says.
export function landing(spec, byId, e, band = 'flow') {
  const modes = modesOf(spec.links?.[e.f])
  if (modes.length === 0) return { modes, mode: null, rule: 'no-landing', detail: `spec has no entry for ${e.f}` }
  if (modes.length > 1) return { modes, mode: null, rule: 'two-landings', detail: `${e.f} is ${modes.join(' and ')}` }
  const [mode] = modes
  if (!LINK_MODES.includes(mode)) return { modes, mode: null, rule: 'unknown-mode', detail: `${e.f} is ${mode}` }
  const a = byId[e.s]
  const b = byId[e.t]
  if (!a || !b) return { modes, mode: null, rule: 'dangling-end', detail: `${a ? e.t : e.s} is not in the model` }
  const ma = kindModeOf(spec, a)
  const mb = kindModeOf(spec, b)
  for (const [n, m] of [[a, ma], [b, mb]])
    if (m === undefined) return { modes, mode: null, rule: 'unknown-kind', detail: `${n.kind} has no entry` }
  const drawn = (m) => m === 'card' || m === 'row'
  if (mode === 'inner') {
    if (!drawn(ma) || !drawn(mb)) return { modes, mode: 'quicklook', demoted: 'end-not-drawn' }
    if (cardOf(byId, a) !== cardOf(byId, b)) return { modes, mode: null, rule: 'inner-across-cards', detail: e.f }
    return { modes, mode: 'inner', exempt: !DRAWN_BANDS.has(band) }
  }
  if (mode === 'arrow' || mode === 'rollup') {
    if (!drawn(ma) || !drawn(mb)) return { modes, mode: 'quicklook', demoted: 'end-not-drawn' }
    if (mode === 'rollup' && cardOf(byId, a) === cardOf(byId, b)) return { modes, mode: null, rule: 'rollup-inside-card', detail: e.f }
    return { modes, mode }
  }
  if (mode === 'chip' && ma === 'hidden' && mb === 'hidden') return { modes, mode: 'quicklook', demoted: 'no-chip-host' }
  return { modes, mode }
}

export function checkC14(model, spec, { hat = spec?.hat, band = 'flow' } = {}) {
  const byId = Object.fromEntries(model.nodes.map((n) => [n.id, n]))
  const violations = specProblems(spec, hat)
  const counts = { arrow: 0, rollup: 0, chip: 0, quicklook: 0, inner: 0, exempt: 0 }
  const seen = new Set()
  for (const e of model.edges) {
    const key = linkKey(e)
    if (seen.has(key)) continue
    seen.add(key)
    const r = landing(spec, byId, e, band)
    if (r.rule) violations.push({ hat, key, rule: r.rule, detail: r.detail })
    else if (r.exempt) counts.exempt++
    else counts[r.mode]++
  }
  return { hat, band, ok: violations.length === 0, links: seen.size, counts, violations }
}

export function checkAllHats(model, specs = SPECS, opts = {}) {
  const results = HATS.filter((h) => specs[h]).map((h) => checkC14(model, specs[h], { ...opts, hat: h }))
  const missing = HATS.filter((h) => !specs[h]).map((h) => ({ hat: h, key: null, rule: 'no-spec', detail: h }))
  const violations = [...missing, ...results.flatMap((r) => r.violations)]
  return { ok: violations.length === 0, results, violations }
}

export function report(res) {
  const lines = res.results.map((r) => `${r.hat}: ${r.ok ? 'ok' : 'FAIL'} ${r.links} links ${JSON.stringify(r.counts)}`)
  for (const v of res.violations) lines.push(`  ${v.hat} ${v.rule} ${v.key ?? ''} ${v.detail}`)
  return lines.join('\n')
}
