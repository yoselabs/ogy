// The architecture of ui/src, enforced (ui/ARCHITECTURE.md): vertical slices under features/, horizontal layers beside them.
//   contracts  imports nothing                 api       imports contracts
//   engine     imports no slice; React only in paint (SVG components), nothing else      ui        imports nothing of ours (the design system)
//   features   import contracts, api, engine, ui and app/providers, never each other
//   app        composes the slices (routes, shell, providers)
// The engine's own layers (below) are the ones the drawing engine grew with: geometry builds tables, routers see boxes, paint
// only reads, and so on.
/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    { name: "no-circular", severity: "error", from: {}, to: { circular: true } },
    {
      name: "no-orphans",
      severity: "error",
      from: { orphan: true, pathNot: ["\\.d\\.ts$"] },
      to: {},
    },
    {
      name: "contracts-import-nothing",
      severity: "error",
      comment: "data contracts (valibot schemas, inferred types) are leaves: they import no other layer",
      from: { path: "^src/contracts" },
      to: { path: "^src/(?!contracts)" },
    },
    {
      name: "api-reads-only-contracts",
      severity: "error",
      comment: "fetch, SSE and query keys know the contracts and nothing of the page or the engine",
      from: { path: "^src/api" },
      to: { path: "^src/(?!api|contracts)" },
    },
    {
      name: "ui-is-the-design-system",
      severity: "error",
      comment: "tokens, typography and the shadcn components know no slice, no engine and no data",
      from: { path: "^src/ui" },
      to: { path: "^src/(?!ui)" },
    },
    {
      name: "engine-has-no-react",
      severity: "error",
      comment: "the drawing engine is framework-free: no router, no state library, no query library, no component library; React only in paint (rule below)",
      from: { path: "^src/engine" },
      to: { path: "node_modules/(wouter|zustand|@tanstack|radix-ui|lucide-react)(/|$)" },
    },
    {
      name: "react-only-in-paint",
      severity: "error",
      comment: "paint draws the board's SVG as typed React components; the rest of the engine knows no React",
      from: { path: "^src/engine", pathNot: "^src/engine/paint/" },
      to: { path: "node_modules/(react|react-dom)(/|$)" },
    },
    {
      name: "engine-knows-no-slice",
      severity: "error",
      comment: "the engine may read the data contracts and nothing else outside itself",
      from: { path: "^src/engine" },
      to: { path: "^src/(features|app|api|ui|main)" },
    },
    {
      name: "features-are-isolated",
      severity: "error",
      comment: "a slice never imports another slice: the app composes them",
      from: { path: "^src/features/([^/]+)/" },
      to: { path: "^src/features/", pathNot: "^src/features/$1/" },
    },
    {
      name: "features-below-the-shell",
      severity: "error",
      comment: "a slice may use the app's providers (model, board bridge, theme) and nothing else of the app",
      from: { path: "^src/features" },
      to: { path: "^src/(app/(?!providers/)|main)" },
    },
    {
      name: "providers-below-the-shell",
      severity: "error",
      comment: "providers do not know the shell or a slice",
      from: { path: "^src/app/providers" },
      to: { path: "^src/(features|main|app/(?!providers/))" },
    },
    {
      name: "shell-not-entry",
      severity: "error",
      from: { path: "^src/app" },
      to: { path: "^src/main" },
    },
    // the engine's own layers
    {
      name: "engine-leaves-import-nothing-above",
      severity: "error",
      comment: "model (shared shapes), bands (the band table), text/wrap (balanced wrap) and the store interface are leaves",
      from: { path: "^src/engine/(model|bands|text/wrap|store)" },
      to: { path: "^src/(?!engine/(model|bands|text/wrap|store))" },
    },
    {
      name: "graph-is-pure",
      severity: "error",
      from: { path: "^src/engine/graph" },
      to: { path: "^src/engine/(projections|registry|views|store)" },
    },
    {
      name: "geometry-not-above",
      severity: "error",
      comment: "geometry builds the table: it never reaches paint, the router, the camera or a view",
      from: { path: "^src/engine/geometry" },
      to: { path: "^src/engine/(paint|router|camera|views|store)" },
    },
    {
      name: "router-reads-only-model",
      severity: "error",
      comment: "a router sees boxes, ports and edges (engine/model) and nothing of geometry, paint or the page",
      from: { path: "^src/engine/router" },
      to: { path: "^src/(?!engine/(router|model))" },
    },
    {
      name: "paint-not-router",
      severity: "error",
      comment: "paint only reads tables and routes; it never routes, measures or moves the camera",
      from: { path: "^src/engine/paint" },
      to: { path: "^src/engine/(router|camera|views|text/canvasMeasure)" },
    },
    {
      name: "camera-is-alone",
      severity: "error",
      comment: "the camera is one transform; it knows no geometry, paint or router",
      from: { path: "^src/engine/camera" },
      to: { path: "^src/(?!engine/(camera|model))" },
    },
    {
      name: "band-layers-are-a-leaf",
      severity: "error",
      comment: "the layer cross-fade only knows band names and the DOM",
      from: { path: "^src/engine/views/layers" },
      to: { path: "^src/(?!engine/(bands|views/layers))" },
    },
    {
      name: "recipes-read-only-the-scene",
      severity: "error",
      comment: "a band's geometry recipe reads the projected scene and the band table; never the graph or the registry",
      from: { path: "^src/engine/geometry" },
      to: { path: "^src/engine/(graph|registry)" },
    },
    {
      name: "layout-is-pure",
      severity: "error",
      comment: "a layout (where cards stand in the world) reads only plain shapes: no geometry table, no router, no paint",
      from: { path: "^src/engine/geometry/(layout|joined)\\.ts$" },
      to: { path: "^src/(?!engine/(model|geometry/(layout|joined)))" },
    },
    {
      name: "perspective-is-data-and-pure",
      severity: "error",
      comment: "hat tables are data and the landing rules and lens facts are pure: they read the graph, the card projection and the spec shape",
      from: { path: "^src/engine/(projections/(perspective|lenses|lensMarks)|registry/perspective)" },
      to: { path: "^src/(?!engine/(bands|model|graph|projections|registry/perspective)|contracts)" },
    },
    {
      name: "chrome-is-data",
      severity: "error",
      comment: "what the toolbar, the lens panel and the quick look say is plain data: it imports nothing of the board",
      from: { path: "^src/engine/views/area/(chrome|lensPanel|view)" },
      to: { path: "^src/(?!engine/(views/area/(chrome|lensPanel|view)|projections/lenses))" },
    },
    {
      name: "hat-models-select-built-tables",
      severity: "error",
      comment: "a hat's model is selected from tables and routes already built: no router and no camera",
      from: { path: "^src/engine/views/area/hatModel" },
      to: { path: "^src/engine/(router/(?!polyline)|camera)" },
    },
    {
      name: "focus-is-classes-only",
      severity: "error",
      comment: "hover and focus toggle classes on what is painted: they import nothing",
      from: { path: "^src/engine/views/area/focus" },
      to: { path: "^src/" },
    },
    {
      name: "quicklook-reads-tables",
      severity: "error",
      comment: "the quick look is built from the stored tables and card scenes: it never routes and never reads the document or the registry",
      from: { path: "^src/engine/views/area/quicklook" },
      to: { path: "^src/engine/(router|registry|graph|text|camera)" },
    },
  ],
  options: {
    doNotFollow: { path: "node_modules" },
    tsConfig: { fileName: "tsconfig.json" },
    parser: "swc",
    tsPreCompilationDeps: true,
    exclude: { path: "^tests" },
  },
};
