// Seeds a running `ogy serve` (see serve.ts) through its own MCP endpoint (POST /mcp/, JSON-RPC, stateless), the same `put` tool an
// agent uses; the QA scripts never shell out to the ogy CLI. Answers go through the app's POST /api/answer, as the page does.
export async function put(base: string, records: unknown[]): Promise<string> {
  const response = await fetch(new URL('/mcp/', base), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Accept: 'application/json, text/event-stream' },
    body: JSON.stringify({ jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'put', arguments: { records: records.map(record => JSON.stringify(record)) } } }),
  });
  const body: any = await response.json();
  const text = JSON.stringify(body.result?.content ?? body.error ?? body);
  if (!response.ok || body.error || body.result?.isError) throw Error(`put failed: ${text}`);
  return text;
}

// Two decisions that look like `product/lending/decision/loan-limit` (one opening note, one area; the ontology allows no two decisions that
// set one entry): one answered through POST /api/answer as the page does, one left waiting. The review strip shows both beside loan-limit.
export async function seedRelated(base: string): Promise<void> {
  await put(base, [
    { address: 'product/lending/quantity/staff-loans', says: 'How many tools a volunteer may hold at once.', is: 3, unit: 'tools' },
    { address: 'product/lending/quantity/weekend-loans', says: 'How many tools a member may hold over a weekend.', is: 3, unit: 'tools' },
    {
      address: 'product/lending/decision/loan-limit-staff',
      question: 'How many tools may a volunteer hold at once?',
      context: 'Lending review, 2026-11-28 (L2). Volunteers run the workshop days and borrow in bulk.',
      options: {
        ten: { label: 'Ten tools', sets: { 'product/lending/quantity/staff-loans': { is: 10 } } },
        same: { label: 'The same as members', sets: { 'product/lending/quantity/staff-loans': { is: 3 } } },
      },
      proposal: { chose: 'same', why: 'One limit is easier to explain.' },
    },
    {
      address: 'product/lending/decision/loan-limit-weekend',
      question: 'May the limit rise for a weekend?',
      context: 'Lending review, 2026-11-28 (L3). Workshops on Saturdays ask for more tools for two days.',
      options: {
        no: { label: 'No, one limit', sets: { 'product/lending/quantity/weekend-loans': { is: 3 } } },
        yes: { label: 'Yes, five on a weekend', sets: { 'product/lending/quantity/weekend-loans': { is: 5 } } },
      },
      proposal: { chose: 'no', why: 'Weekend stock is thin.' },
    },
  ]);
  const version = (await (await fetch(new URL('/api/standing', base))).json()).version;
  const response = await fetch(new URL('/api/answer', base), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision: 'product/lending/decision/loan-limit-staff', option: 'ten', said: 'Volunteers get ten tools', version }),
  });
  if (!response.ok) throw Error(`seedRelated: answer refused: ${await response.text()}`);
}
