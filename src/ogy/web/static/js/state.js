import { adapt } from "./model/adapt.js";

// The one inspection document the page holds, adapted. Only a new document changes it.
export function createStore() {
  let state = { doc: null, model: null, version: null };
  const listeners = new Set();
  function dispatch(action) {
    if (action.type !== "applyDocument") throw new Error(`Unknown board action: ${action.type}`);
    state = { doc: action.document, model: adapt(action.document), version: action.document.snapshot.version };
    for (const listener of listeners) listener(state);
    return state;
  }
  return { dispatch, getState: () => state, subscribe: (listener) => (listeners.add(listener), () => listeners.delete(listener)) };
}
