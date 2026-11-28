// Layer edges of ui/src (see ui/README.md): data, graph, store and registry are below the shell and never import it.
// data and registry are leaves of the page (no DOM, no store); graph is pure; projections only read graph and registry.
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
      name: "data-not-shell",
      severity: "error",
      comment: "data (schemas, loaders) must not reach up",
      from: { path: "^src/data" },
      to: { path: "^src/(shell|store|projections|index)" },
    },
    {
      name: "graph-not-shell",
      severity: "error",
      comment: "graph is pure",
      from: { path: "^src/graph" },
      to: { path: "^src/(shell|store|projections|registry|index)" },
    },
    {
      name: "registry-not-shell",
      severity: "error",
      from: { path: "^src/registry" },
      to: { path: "^src/(shell|store|projections|index)" },
    },
    {
      name: "store-not-shell",
      severity: "error",
      from: { path: "^src/store" },
      to: { path: "^src/(shell|index)" },
    },
    {
      name: "projections-not-shell",
      severity: "error",
      from: { path: "^src/projections" },
      to: { path: "^src/(shell|index)" },
    },
    {
      name: "leaves-import-nothing-above",
      severity: "error",
      comment: "model (shared shapes), bands (the band table) and text/wrap (balanced wrap) are leaves: they import no other layer",
      from: { path: "^src/(model|bands|text/wrap)" },
      to: { path: "^src/(?!model|bands|text/wrap)" },
    },
    {
      name: "geometry-not-above",
      severity: "error",
      comment: "geometry builds the table: it never reaches paint, the router, the camera, a view or the shell",
      from: { path: "^src/geometry" },
      to: { path: "^src/(paint|router|camera|views|shell|store|data|index)" },
    },
    {
      name: "router-reads-only-model",
      severity: "error",
      comment: "a router sees boxes, ports and edges (src/model) and nothing of geometry, paint or the page",
      from: { path: "^src/router" },
      to: { path: "^src/(?!router|model)" },
    },
    {
      name: "paint-not-router",
      severity: "error",
      comment: "paint only reads tables and routes; it never routes, measures or moves the camera",
      from: { path: "^src/paint" },
      to: { path: "^src/(router|camera|views|shell|store|data|index|text/canvasMeasure)" },
    },
    {
      name: "camera-is-alone",
      severity: "error",
      comment: "the camera is one transform; it knows no geometry, paint or router",
      from: { path: "^src/camera" },
      to: { path: "^src/(?!camera|model)" },
    },
    {
      name: "band-layers-are-a-leaf",
      severity: "error",
      comment: "the layer cross-fade only knows band names and the DOM: no geometry, no router, no camera, no data",
      from: { path: "^src/views/layers" },
      to: { path: "^src/(?!bands|views/layers)" },
    },
    {
      name: "recipes-read-only-the-scene",
      severity: "error",
      comment: "a band's geometry recipe (head, slots, columns, table) reads the projected scene and the band table; never the graph",
      from: { path: "^src/geometry" },
      to: { path: "^src/(graph|registry)" },
    },
    {
      name: "views-not-shell",
      severity: "error",
      from: { path: "^src/views" },
      to: { path: "^src/(shell|index)" },
    },
    {
      name: "shell-not-entry",
      severity: "error",
      from: { path: "^src/shell" },
      to: { path: "^src/index" },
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
