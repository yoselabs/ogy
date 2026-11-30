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
