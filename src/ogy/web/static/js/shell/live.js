// The standing facts as the page holds them. Computing them reads the whole KB, so they are loaded once and asked again only when
// the server says the snapshot version moved (a `version` event on the stream, and again on every reconnect), never on a timer.
// `load` brings the inspection and the standing facts of the same version together.
export function createLive(load) {
  const listeners = new Set();
  const state = { data: null, error: null, updated: null, loading: false };
  let loaded = null;
  let latest = null; // the newest version the server announced
  const emit = () => {
    for (const listener of listeners) listener(state);
  };
  async function refresh() {
    if (state.loading) return;
    state.loading = true;
    emit();
    try {
      const data = await load();
      if (data.version !== loaded) state.updated = new Date();
      loaded = data.version;
      Object.assign(state, { data, error: null });
    } catch (error) {
      state.error = error;
    }
    state.loading = false;
    emit();
    if (latest && latest !== loaded && !state.error) return refresh(); // a version came in while this one loaded
  }
  return {
    state,
    refresh,
    // The server announced a version: ask again only when it is not the one the page holds.
    notify(version) {
      latest = version;
      if (version !== loaded) return refresh();
    },
    subscribe: (listener) => (listeners.add(listener), listener(state), () => listeners.delete(listener)),
    start: refresh,
  };
}
