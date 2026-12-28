// SpecItOut for OpenCode: the policy guard, policy markers and session reset, as an OpenCode plugin.
// Every decision is made by scripts/policy.py (host-neutral commands guard | record | start); this
// file only relays. It never fails a session: any error allows the call. An edit whose target it cannot
// read is refused, so that a renamed tool input shows at once instead of turning the guard off.
// Install: `sio-opencode --project <dir>` links this directory into
// <dir>/.opencode/plugins/specitout (OpenCode 2.x loads a plugin directory's server.ts; a config path to a
// single file is skipped). The plugin root is found through that link; SPECITOUT_PLUGIN_ROOT overrides it.
import { Plugin } from "@opencode/plugin"
import { execFileSync } from "node:child_process"
import { existsSync, realpathSync } from "node:fs"
import { homedir } from "node:os"
import { dirname, join, resolve } from "node:path"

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

// The headers of a patch that name a file. OpenCode trims these lines, so they are read trimmed here too.
const PATCH_HEADERS = ["*** Add File:", "*** Update File:", "*** Delete File:", "*** Move to:"]

// The files an edit tool is about to change, as its input names them: `path` in OpenCode 2, `filePath` in
// OpenCode 1; `patch` carries only its text.
function targets(tool: string, input: any): string[] {
  const named = tool === "patch"
    ? String(input?.patchText ?? "").split("\n").map((l) => l.trim())
        .flatMap((l) => PATCH_HEADERS.filter((h) => l.startsWith(h)).map((h) => l.slice(h.length).trim()))
    : [[input?.path, input?.filePath].find((p) => typeof p === "string" && p)]
  return [...new Set(named.filter((p): p is string => !!p))]
}

// The absolute path OpenCode will open: `~` is the home folder, anything relative starts at the session's folder.
function absolute(path: string, cwd: string): string {
  return resolve(cwd, path === "~" || path.startsWith("~/") ? join(homedir(), path.slice(1)) : path)
}

function inProject(cwd: string): boolean {
  for (let d = resolve(cwd); ; d = dirname(d)) {
    if (existsSync(join(d, ".specitout/sdd.json")) || existsSync(join(d, ".specitout/docs.json"))) return true
    if (d === dirname(d)) return false
  }
}

// The guard: exit 3 means deny; the reason is thrown so the call is rejected before it runs. A patch is refused
// as a whole when any of its files is.
function before(tool: string, input: any, sessionID: string, agent: string | undefined, cwd: string) {
  if (!ROOT) return
  let checks: string[][] = []
  if (tool === "shell" || tool === "bash") checks = [["--bash", String(input?.command ?? "")]]
  else if (EDIT_TOOLS.has(tool)) {
    checks = targets(tool, input).map((p) => ["--edit", absolute(p, cwd)])
    if (!checks.length && inProject(cwd)) {
      throw new Error(`SpecItOut policy guard: the \`${tool}\` call names no file the guard can check ` +
        `(input keys: ${Object.keys(input ?? {}).join(", ") || "none"}), so it was refused.`)
    }
  }
  for (const what of checks) {
    const r = policy(["guard", ...what, ...ident(sessionID, agent), "--cwd", cwd])
    if (r.code === 3) throw new Error(JSON.parse(r.out).reason)
  }
}

// After a completed shell call: a `sio-policy need` marks its topics for this context.
function after(tool: string, input: any, sessionID: string, agent: string | undefined, cwd: string) {
  if (!ROOT || !(tool === "shell" || tool === "bash")) return
  const cmd = String(input?.command ?? "")
  if (/\bsio-policy\s+need\b/.test(cmd)) policy(["record", "--bash", cmd, ...ident(sessionID, agent)], cwd)
}

// OpenCode 2.x
export default Plugin.define({
  id: "specitout",
  async setup(ctx) {
    // The session's folder. OpenCode 2 runs plugins in a background service whose own folder is the home folder,
    // so process.cwd() would put every session outside its project.
    const cwd = (ctx as any).location?.directory ?? process.cwd()
    await ctx.tool.hook("execute.before", (e: any) => before(e.tool, e.input, e.sessionID, e.agent, cwd))
    await ctx.tool.hook("execute.after", (e: any) => { if (e.status === "completed") after(e.tool, e.input, e.sessionID, e.agent, cwd) })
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
  "tool.execute.after": async (input: any, output: any) => after(input.tool, output?.args ?? input.args, input.sessionID, undefined, directory),
  "shell.env": async (_input: any, output: any) => {
    output.env.CLAUDE_PLUGIN_ROOT = ROOT
    output.env.PATH = `${ROOT}/bin:${output.env.PATH ?? process.env.PATH}`
  },
  event: async ({ event }: any) => {
    if (event.type === "session.compacted") policy(["start", "--session", event.properties?.sessionID ?? "", "--source", "compact"])
  },
})
