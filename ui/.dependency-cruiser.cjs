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
