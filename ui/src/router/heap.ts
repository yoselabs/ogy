// A binary min-heap of (priority, state) pairs for the grid search, on typed arrays: no allocation per push or pop.

export class Heap {
  private f = new Float64Array(1024);
  private s = new Int32Array(1024);
  private n = 0;
  /** The priority of the pair `pop` returned last. */
  top = 0;
  get size(): number {
    return this.n;
  }
  push(f: number, s: number): void {
    if (this.n === this.f.length) this.grow();
    let k = this.n++;
    while (k > 0) {
      const p = (k - 1) >> 1;
      if ((this.f[p] as number) <= f) break;
      this.f[k] = this.f[p] as number;
      this.s[k] = this.s[p] as number;
      k = p;
    }
    this.f[k] = f;
    this.s[k] = s;
  }
  /** The state of the smallest pair; its priority is left in `top`. */
  pop(): number {
    const state = this.s[0] as number;
    this.top = this.f[0] as number;
    this.n--;
    if (this.n > 0) {
      const f = this.f[this.n] as number;
      const s = this.s[this.n] as number;
      let k = 0;
      for (;;) {
        const a = 2 * k + 1;
        if (a >= this.n) break;
        const c = a + 1 < this.n && (this.f[a + 1] as number) < (this.f[a] as number) ? a + 1 : a;
        if ((this.f[c] as number) >= f) break;
        this.f[k] = this.f[c] as number;
        this.s[k] = this.s[c] as number;
        k = c;
      }
      this.f[k] = f;
      this.s[k] = s;
    }
    return state;
  }
  private grow(): void {
    const f = new Float64Array(this.f.length * 2);
    const s = new Int32Array(this.s.length * 2);
    f.set(this.f);
    s.set(this.s);
    this.f = f;
    this.s = s;
  }
}
