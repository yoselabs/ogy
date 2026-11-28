// Starts `ogy serve` for one knowledge base and resolves with the plain URL it prints. Run from the repository root.
import { type ChildProcess, spawn } from 'node:child_process';

export interface Board { server: ChildProcess; url: string }

export async function startBoard(repo: string): Promise<Board> {
  const server = spawn('uv', ['run', '--frozen', '--no-sync', 'ogy', '--repo', repo, 'serve', '--port', '0'],
    { env: { ...process.env, TMPDIR: '/var/tmp' } });
  const url = await new Promise<string>((resolve, reject) => {
    const seen = (chunk: Buffer) => { const match = String(chunk).match(/http:\/\/\S+/); if (match) resolve(match[0]); };
    server.stdout?.on('data', seen);
    server.stderr?.on('data', seen);
    server.on('exit', code => reject(Error('server exited ' + code)));
    server.on('error', reject);
  }).catch(error => { server.kill(); throw error; });
  return { server, url };
}

export function stopBoard(server: ChildProcess): Promise<void> {
  return new Promise(resolve => { server.once('exit', () => resolve()); server.kill(); });
}
