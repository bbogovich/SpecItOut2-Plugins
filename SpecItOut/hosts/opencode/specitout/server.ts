// SpecItOut for OpenCode: the policy guard, policy markers and session reset, as an OpenCode plugin.
// Every decision is made by scripts/policy.py (host-neutral commands guard | record | start); this
// file only relays. It never fails a session: any error allows the call.
// Install: SpecItOut-Plugins/opencode/install.py --project <dir> links this directory into
// <dir>/.opencode/plugins/specitout (OpenCode 2.x loads a plugin directory's server.ts; a config path to a
// single file is skipped). The plugin root is found through that link; SPECITOUT_PLUGIN_ROOT overrides it.
import { Plugin } from "@opencode/plugin"
import { execFileSync } from "node:child_process"
import { realpathSync } from "node:fs"
import { dirname } from "node:path"

const ROOT = process.env.SPECITOUT_PLUGIN_ROOT ?? dirname(dirname(dirname(realpathSync(import.meta.dir))))
const POLICY = `${ROOT}/scripts/policy.py`
const EDIT_TOOLS = new Set(["edit", "write", "patch"])

function policy(args: string[], cwd?: string): { code: number; out: string } {
  try {
    return { code: 0, out: execFileSync("python3", [POLICY, ...args], { cwd, encoding: "utf8", timeout: 10_000 }) }
  } catch (e: any) {
    return { code: typeof e.status === "number" ? e.status : 0, out: String(e.stdout ?? "") }
  }
}

function ident(sessionID: string, agent?: string): string[] {
  return ["--session", sessionID, ...(agent ? ["--agent", agent] : [])]
}

// The guard: exit 3 means deny; the reason is thrown so the call is rejected before it runs.
function before(tool: string, input: any, sessionID: string, agent: string | undefined, cwd: string) {
  if (!ROOT) return
  const what = tool === "shell" || tool === "bash" ? ["--bash", String(input?.command ?? "")]
             : EDIT_TOOLS.has(tool) && input?.filePath ? ["--edit", String(input.filePath)] : null
  if (!what) return
  const r = policy(["guard", ...what, ...ident(sessionID, agent), "--cwd", cwd])
  if (r.code === 3) throw new Error(JSON.parse(r.out).reason)
}

// After a completed shell call: a `sio-policy need` marks its topics for this context.
function after(tool: string, input: any, sessionID: string, agent?: string) {
  if (!ROOT || !(tool === "shell" || tool === "bash")) return
  const cmd = String(input?.command ?? "")
  if (/\bsio-policy\s+need\b/.test(cmd)) policy(["record", "--bash", cmd, ...ident(sessionID, agent)])
}

// OpenCode 2.x
export default Plugin.define({
  id: "specitout",
  async setup(ctx) {
    const cwd = process.cwd()
    await ctx.tool.hook("execute.before", (e: any) => before(e.tool, e.input, e.sessionID, e.agent, cwd))
    await ctx.tool.hook("execute.after", (e: any) => { if (e.status === "completed") after(e.tool, e.input, e.sessionID, e.agent) })
    await ctx.shell.hook("create.before", (e: any) => {      // skill bodies name ${CLAUDE_PLUGIN_ROOT}; the shell expands it
      e.env.CLAUDE_PLUGIN_ROOT = ROOT
      e.env.PATH = `${ROOT}/bin:${e.env.PATH ?? process.env.PATH}`
    })
    await ctx.session.hook("compaction", (e: any) => { policy(["start", "--session", e.sessionID, "--source", "compact"]) })
  },
})

// OpenCode 1.x
export const server = async ({ directory }: { directory: string }) => ({
  "tool.execute.before": async (input: any, output: any) => before(input.tool, output.args, input.sessionID, undefined, directory),
  "tool.execute.after": async (input: any, output: any) => after(input.tool, output?.args ?? input.args, input.sessionID),
  "shell.env": async (_input: any, output: any) => {
    output.env.CLAUDE_PLUGIN_ROOT = ROOT
    output.env.PATH = `${ROOT}/bin:${output.env.PATH ?? process.env.PATH}`
  },
  event: async ({ event }: any) => {
    if (event.type === "session.compacted") policy(["start", "--session", event.properties?.sessionID ?? "", "--source", "compact"])
  },
})
