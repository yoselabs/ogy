// PerspectiveSpec tables (strategy 3.2, contract section 1). Data only: no DOM, no imports.
// A hat is a filter, never a permission. The tables are a proposal; the owner has not seen them.
// Where the strategy is silent (Operate, some field words) the choice is my reading and says so.

// Every field word on a link in the tool-library data, plus `sets` and `because` (strategy 3.2).
export const FIELDS = [
  'accepts', 'actor', 'after', 'allows', 'because', 'calls', 'chose', 'constrains', 'covers_ends',
  'default', 'delegated', 'derived', 'event', 'for', 'from', 'includes', 'max', 'names', 'offers',
  'on', 'performs', 'realizes', 'satisfies', 'schedule', 'serves', 'sets', 'shows', 'start', 'then',
  'to', 'unlike', 'uses', 'when',
]
export const KINDS = [
  'actor', 'area', 'attribute', 'capability', 'case', 'choice', 'decision', 'dependency', 'end',
  'entity', 'enum', 'goal', 'handler', 'interface', 'option', 'proposal', 'quantity', 'rule',
  'setting', 'state', 'step', 'term', 'timeout', 'transition', 'workaround', 'workflow',
]
export const LINK_MODES = ['arrow', 'rollup', 'chip', 'quicklook', 'inner']
export const KIND_MODES = ['card', 'row', 'chip', 'hidden']
export const LAYOUTS = ['product', 'joined']
export const LENSES = ['coverage', 'waiting', 'work', 'workflow', 'impact']

// Declarative helper: a mode lists its words; a word in two modes or none throws at load time.
function table(keys, groups) {
  const out = {}
  for (const [value, names] of Object.entries(groups)) {
    for (const name of names.split(' ').filter(Boolean)) {
      if (!keys.includes(name)) throw new Error(`unknown word ${name}`)
      if (name in out) throw new Error(`${name} listed twice`)
      out[name] = value
    }
  }
  const lost = keys.filter((k) => !(k in out))
  if (lost.length) throw new Error(`no entry for ${lost.join(', ')}`)
  return out
}
const kinds = (g) => table(KINDS, g)
const links = (g) => table(FIELDS, g)

const PRODUCT_CARDS = 'goal capability actor workflow entity quantity enum rule decision'
const PRODUCT_ROWS = 'step case end attribute state transition'
const SOFTWARE_CARDS = 'interface handler dependency setting'

// Business: what the product does, for whom, what waits for my answer. Software is not shown;
// `serves` and `performs` become the "carried by n" chip on a step.
const business = {
  hat: 'business',
  layout: 'product',
  kinds: kinds({
    card: PRODUCT_CARDS,
    row: PRODUCT_ROWS,
    chip: 'term',
    hidden: `${SOFTWARE_CARDS} timeout choice workaround option proposal area`,
  }),
  layerKinds: { software: { rule: 'hidden', decision: 'hidden' } },
  links: links({
    arrow: 'realizes for calls event sets on from to covers_ends',
    inner: 'then start',
    chip: 'actor constrains when default after max schedule allows includes offers names derived serves performs',
    quicklook: 'accepts shows uses satisfies because chose delegated unlike',
  }),
  cardItems: {
    capability: {
      map: ['says', 'rel:realizes'],
      flow: ['says', 'rel:realizes', 'rel:for'],
      detail: ['says', 'rel:realizes', 'rel:for', 'gaps'],
    },
    workflow: { map: ['says', 'start'], flow: ['says', 'steps'], detail: ['says', 'steps', 'rows', 'effects'] },
  },
  emphasis: ['says', 'gaps-in-business-words', 'open-questions'],
  colourBy: 'kind',
  greyWhen: null, // nothing is greyed; a waiting entry gets a status dot
  lenses: ['coverage', 'waiting', 'workflow'],
  lensEffect: {
    coverage: { recolours: 'gap', on: ['step', 'case'] },
    waiting: { recolours: 'status-dot', on: ['decision', 'proposal', 'rule'] },
    workflow: { recolours: 'order', on: ['step', 'case', 'end'] },
  },
}

// Design: what carries each step, what is not covered, which software decisions are open.
const design = {
  hat: 'design',
  layout: 'joined',
  kinds: kinds({
    card: `${PRODUCT_CARDS} ${SOFTWARE_CARDS}`,
    row: `${PRODUCT_ROWS} timeout`,
    chip: 'term',
    hidden: 'choice workaround option proposal area',
  }),
  layerKinds: {},
  links: links({
    arrow: 'serves performs uses shows accepts realizes calls event for sets on from to covers_ends',
    rollup: 'satisfies',
    inner: 'then start',
    chip: 'constrains default actor when after max schedule allows includes offers names derived',
    quicklook: 'because chose delegated unlike',
  }),
  cardItems: {
    handler: {
      map: ['says', 'rel:serves'],
      flow: ['says', 'rel:serves', 'rel:performs'],
      detail: ['says', 'rel:serves', 'rel:performs', 'src'],
    },
  },
  emphasis: ['gaps', 'open-software-decisions'],
  colourBy: 'kind',
  greyWhen: 'product-part-waits-on-business-decision',
  lenses: ['coverage', 'waiting', 'workflow', 'impact'],
  lensEffect: {
    coverage: { recolours: 'gap-hole', on: ['step', 'case'] },
    waiting: { recolours: 'grey-with-reason', on: ['step', 'case', 'workflow'] },
    workflow: { recolours: 'order-with-carrier', on: ['step', 'case', 'end', 'handler'] },
    impact: { recolours: 'sets-target', on: ['entity', 'attribute', 'state', 'quantity', 'setting'] },
  },
}

// Build: for this slice, what do I build, with what, how is it proved. Product cards are context.
const build = {
  hat: 'build',
  layout: 'joined',
  kinds: kinds({
    card: `${SOFTWARE_CARDS} workflow rule decision`,
    row: 'step case end timeout',
    chip: 'term goal capability actor entity quantity enum attribute state transition',
    hidden: 'choice workaround option proposal area',
  }),
  layerKinds: { product: { rule: 'chip', decision: 'hidden' } },
  links: links({
    arrow: 'performs uses serves satisfies shows accepts calls on from to',
    rollup: 'realizes',
    inner: 'then start',
    chip: 'for actor constrains default when after max schedule allows includes offers names derived event sets covers_ends',
    quicklook: 'because chose delegated unlike',
  }),
  cardItems: {
    handler: {
      map: ['says', 'invoked'],
      flow: ['says', 'invoked', 'rel:performs'],
      detail: ['says', 'invoked', 'rel:performs', 'src', 'proof', 'work'],
    },
  },
  emphasis: ['invoked_as', 'src', 'proof', 'work'],
  colourBy: 'work',
  greyWhen: 'product-context',
  lenses: ['coverage', 'work', 'workflow'],
  lensEffect: {
    coverage: { recolours: 'gap-hole', on: ['step', 'case'] },
    work: { recolours: 'work-word', on: ['handler', 'interface', 'dependency', 'setting'] },
    workflow: { recolours: 'order-with-carrier', on: ['step', 'case', 'end', 'handler'] },
  },
}

// Operate (my reading; the strategy names the hat but gives it no row): what runs, with which
// settings, calling what, and what is set to happen later or to fail.
const operate = {
  hat: 'operate',
  layout: 'joined',
  kinds: kinds({
    card: 'interface handler dependency setting workflow',
    row: 'step case end timeout workaround',
    chip: 'term',
    hidden:
      'goal capability actor entity quantity enum rule decision attribute state transition choice option proposal area',
  }),
  layerKinds: {},
  links: links({
    arrow: 'performs uses serves calls event on from to schedule after max',
    rollup: 'shows accepts',
    inner: 'then start',
    chip: 'default allows includes offers names derived when',
    quicklook: 'realizes for sets actor constrains satisfies covers_ends because chose delegated unlike',
  }),
  cardItems: {
    setting: { map: ['says', 'value'], flow: ['says', 'value', 'rel:uses'], detail: ['says', 'value', 'rel:uses', 'src'] },
  },
  emphasis: ['settings', 'timeouts', 'workarounds'],
  colourBy: 'kind',
  greyWhen: 'not-running',
  lenses: ['waiting', 'workflow'],
  lensEffect: {
    waiting: { recolours: 'status-dot', on: ['timeout', 'workaround', 'setting'] },
    workflow: { recolours: 'order-with-carrier', on: ['step', 'case', 'end', 'handler'] },
  },
}

// All hats: one person, one hat at a time; the Design set on the Design layout (hat keys 1 to 4).
const all = {
  ...structuredClone(design),
  hat: 'all',
  greyWhen: null, // nothing is forbidden, nothing greyed until a hat is chosen
  lenses: ['coverage', 'waiting', 'work', 'workflow', 'impact'],
}
all.lensEffect.work = { recolours: 'work-word', on: ['handler', 'interface', 'dependency', 'setting'] }

export const SPECS = { business, design, build, operate, all }
export const HATS = Object.keys(SPECS)
export default SPECS
