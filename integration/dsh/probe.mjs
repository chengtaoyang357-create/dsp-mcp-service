// Local software acceptance only: uses DSH's actual ToolRuntime and official MCP plugin.
// Keep Linker running: this probe uses its local ZeroMQ publication. No cloud requests.
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import { writeFile, readFile } from 'node:fs/promises';

const installRoot = process.argv[2]; // absolute node_modules/@deepseek-ai directory
if (!installRoot) throw new Error('Supply the installed node_modules/@deepseek-ai directory');
const project = resolve(import.meta.dirname, '../..');
process.chdir(project);
const config = JSON.parse(await readFile(resolve(project, 'config.json'), 'utf8'));
if (config.mode !== 'udp') throw new Error('Requires UDP mode; no simulation fallback');
if (config.dsp_udp?.transport !== 'linker_zmq') throw new Error('Requires linker_zmq transport; no second UDP receiver');
if (process.platform !== 'win32') throw new Error('This acceptance profile is Windows-specific');
const port = Number(config.dsp_udp.linker_port);
if (!Number.isInteger(port) || port < 1 || port > 65535) throw new Error('Invalid Linker port');
process.env.DSH_HOME = resolve(project, '.dsh');
process.env.DSH_TELEMETRY_DISABLED = '1';
process.env.DSH_PERMISSION_MODE = 'read-only';
const load = (pkg, file = 'index.js') => import(pathToFileURL(resolve(installRoot, pkg, 'lib', file)).href);
const { runProfile } = await load('dsh', 'profile-boot.js');
const { loadLayeredEnv } = await load('dsh-app-boot');
const { ctx, shutdown } = await runProfile({
  environment: loadLayeredEnv('dsh'), profile: 'web',
  patchFiles: [resolve(import.meta.dirname, 'dsp.patch.yml')], args: ['--no-open'],
});
const evidence = { timestamp: new Date().toISOString(), category: 'real_software_calls_not_hardware_validation', visibleTools: [], schemas: [], calls: [] };
let code = 0;
try {
  evidence.visibleTools = ctx.tools.schemas().map(s => s.name);
  evidence.schemas = ctx.tools.schemas().filter(s => s.name.startsWith('mcp__dsp__'));
  const expected = ['get_dsp_status', 'read_displacement', 'read_temperature', 'read_recent_logs', 'analyze_displacement_window'];
  const extras = evidence.visibleTools.filter(name => !expected.some(tool => name === `mcp__dsp__${tool}`));
  if (extras.length) throw new Error(`Unexpected model tools: ${extras.join(', ')}`);
  for (const name of expected) {
    if (!evidence.schemas.some(s => s.name === `mcp__dsp__${name}`)) throw new Error(`Missing ${name}`);
  }
  // Let the real receiver reach its configured no-packet timeout; never send packets.
  await new Promise(resolve => setTimeout(resolve, 2500));
  for (const name of expected) {
    const result = await ctx.tools.execute({callId: `acceptance-${name}`, name: `mcp__dsp__${name}`,
      arguments: name === 'read_recent_logs' ? {lines: 3} : {}, signal: AbortSignal.timeout(20000)});
    evidence.calls.push({name: `mcp__dsp__${name}`, result});
    if (result.isError) throw new Error(`DSH tool transport/execution failed: ${name}`);
  }
} catch (error) {
  evidence.error = String(error); code = 1;
} finally {
  await shutdown.shutdown(code);
  evidence.shutdownReturned = true;
  await writeFile(resolve(project, process.argv[3] || 'docs/deepseek_waveform_probe.json'), JSON.stringify(evidence, null, 2) + '\n');
  console.log(JSON.stringify({tools: evidence.schemas.map(s => s.name), calls: evidence.calls.length, shutdownReturned: true, error: evidence.error}));
  process.exitCode = code;
}
