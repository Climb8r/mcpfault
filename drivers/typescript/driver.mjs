// Client driver for the official MCP TypeScript SDK.
// Usage: node driver.mjs URL [--tool NAME] [--timeout SECONDS|none]
// Connects, calls one tool, then checks the session with tools/list.
// Prints one JSON object on stdout.
import { readFileSync } from 'node:fs';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { StreamableHTTPClientTransport } from '@modelcontextprotocol/sdk/client/streamableHttp.js';

const SDK_VERSION = JSON.parse(
  readFileSync(new URL('./node_modules/@modelcontextprotocol/sdk/package.json', import.meta.url)),
).version;
const REQUEST_TIMEOUT = -32001;

const args = process.argv.slice(2);
const url = args[0];
const opt = (name, dflt) => {
  const i = args.indexOf(name);
  return i >= 0 ? args[i + 1] : dflt;
};
const tool = opt('--tool', 'test_simple_text');
const timeoutArg = opt('--timeout', 'none');
const reqOpts = timeoutArg === 'none' ? undefined : { timeout: Number(timeoutArg) * 1000 };

const describe = (e) => ({
  error_type: e?.constructor?.name ?? typeof e,
  error_code: typeof e?.code === 'number' ? e.code : null,
  error_message: String(e?.message ?? e).slice(0, 200),
  is_timeout: e?.code === REQUEST_TIMEOUT,
});

const out = { sdk: 'typescript', sdk_version: SDK_VERSION };
try {
  const client = new Client({ name: 'mcpfault-driver', version: '0.1.0' });
  await client.connect(new StreamableHTTPClientTransport(new URL(url)));
  const t = performance.now();
  try {
    const r = await client.callTool({ name: tool, arguments: {} }, undefined, reqOpts);
    out.call = r.isError ? 'error' : 'ok';
    out.result_chars = (r.content ?? []).reduce((n, c) => n + (c.text?.length ?? 0), 0);
  } catch (e) {
    out.call = 'error';
    Object.assign(out, describe(e));
  }
  out.call_s = +((performance.now() - t) / 1000).toFixed(3);
  try {
    await client.listTools(undefined, { timeout: 5000 });
    out.session_after = 'alive';
  } catch (e) {
    out.session_after = 'dead';
    out.session_error = describe(e).error_message;
  }
  // Report before teardown, so a client that hangs on close still gets its
  // call outcome recorded.
  console.log(JSON.stringify({ ...out, phase: 'teardown' }));
  await Promise.race([client.close().catch(() => {}), new Promise((r) => setTimeout(r, 2000))]);
  out.phase = 'done';
} catch (e) {
  out.call = 'crash';
  Object.assign(out, describe(e));
}
console.log(JSON.stringify(out));
process.exit(0);
