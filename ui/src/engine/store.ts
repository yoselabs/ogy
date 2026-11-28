// The tiny store interface the engine writes and a front end reads (React's useSyncExternalStore, zustand, a test):
// `get` returns the same object until the next `set`, `subscribe` returns its own unsubscribe.

export interface ReadStore<T> {
  get(): T;
  subscribe(listener: () => void): () => void;
}

export interface WriteStore<T> extends ReadStore<T> {
  set(next: T): void;
}

export function createStore<T>(initial: T): WriteStore<T> {
  let value = initial;
  const listeners = new Set<() => void>();
  return {
    get: () => value,
    set(next) {
      value = next;
      for (const listener of [...listeners]) listener();
    },
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}
