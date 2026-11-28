// A binary min-heap of (priority, state) pairs for the grid search.

export class Heap {
  private readonly f: number[] = [];
  private readonly s: number[] = [];
  get size(): number {
    return this.f.length;
  }
  push(f: number, s: number): void {
    let k = this.f.length;
    this.f.push(f);
    this.s.push(s);
    while (k > 0) {
      const p = (k - 1) >> 1;
      if ((this.f[p] as number) <= f) break;
      this.swap(k, p);
      k = p;
    }
  }
  pop(): [number, number] {
    const top: [number, number] = [this.f[0] as number, this.s[0] as number];
    const lastF = this.f.pop() as number;
    const lastS = this.s.pop() as number;
    if (this.f.length > 0) {
      this.f[0] = lastF;
      this.s[0] = lastS;
      let k = 0;
      for (;;) {
        const a = 2 * k + 1;
        let c = k;
        if (a < this.f.length && (this.f[a] as number) < (this.f[c] as number)) c = a;
        if (a + 1 < this.f.length && (this.f[a + 1] as number) < (this.f[c] as number)) c = a + 1;
        if (c === k) break;
        this.swap(c, k);
        k = c;
      }
    }
    return top;
  }
  private swap(a: number, b: number): void {
    [this.f[a], this.f[b]] = [this.f[b] as number, this.f[a] as number];
    [this.s[a], this.s[b]] = [this.s[b] as number, this.s[a] as number];
  }
}
