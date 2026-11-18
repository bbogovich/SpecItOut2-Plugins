// VaultItOut for OpenCode 2.x — what the Claude Code plugin's hooks do, as an OpenCode server plugin.
//
//   Claude Code SessionStart  → `context` hook: the vault's state (once per session, cached) is added to the
//                               system prompt of every model call. The policies themselves come from the
//                               `instructions` entries the installer writes, so they survive compaction.
//   Claude Code Stop          → `context` hook as well: after CAPTURE_AFTER tool calls without a vault write
//                               the system prompt carries a capture check; after a capture without a daily-log
//                               entry, a log reminder. OpenCode documents no turn-end hook, and a system-prompt
//                               note reaches the model on its next call — which is when it can act on it.
//   bin/ on the PATH          → `shell` hook: every shell the agent starts finds sio-vault and vault-policy.
//
// Installed by SpecItOut-Plugins/opencode/install.py (a symlink in ~/.config/opencode/plugins/). Never fails
// a session: every error leaves the call unchanged. Standard library only (node:), no npm packages.
import { Plugin } from "@opencode/plugin"
import { execFileSync } from "node:child_process"
import { realpathSync } from "node:fs"
import { dirname, join } from "node:path"

// hosts/opencode/vaultitout/server.ts → the plugin root, through the installer's symlink.
const ROOT = process.env.VAULTITOUT_ROOT ?? dirname(dirname(dirname(realpathSync(import.meta.dir))))
const HOOK = join(ROOT, "scripts", "vault_hook.py")
const CAPTURE_AFTER = Number(process.env.VAULTITOUT_CAPTURE_AFTER ?? 15)
// A vault write: capture, memory, trouble, log, meta, link, unlink, edit.
const WRITE = /\b(?:sio-vault|vg)\s+(capture|memory|trouble|log|meta|link|unlink|edit)\b/

type State = { context?: string; tools: number; sinceWrite: number; captured: boolean; logged: boolean }
const sessions = new Map<string, State>()
const state = (id: string): State => {
  let s = sessions.get(id)
  if (!s) { s = { tools: 0, sinceWrite: 0, captured: false, logged: false }; sessions.set(id, s) }
  return s
}

// The same text Claude Code gets at session start, minus the policies (instructions carry them).
function vaultContext(): string {
  try {
    return execFileSync("python3", [HOOK, "context"], { encoding: "utf8", timeout: 12_000, input: "" }).trim()
  } catch {
    return "Vault: UNAVAILABLE (vault_hook.py did not respond) — say so rather than skipping vault-first retrieval."
  }
}

function nudges(s: State): string[] {
  const out: string[] = []
  if (s.sinceWrite >= CAPTURE_AFTER) {
    out.push(`Vault capture check: ${s.sinceWrite} tool calls in this session since the last vault write. ` +
      "If this work produced a finding the vault does not hold — a root cause, a worked-out fact, a tool that " +
      "behaved differently than documented, a workaround, a decision and its rationale — capture it now " +
      "(`sio-vault trouble | memory | capture`, per the vault-capture policy), then continue. If nothing is " +
      "worth keeping, continue without comment.")
  }
  if (s.captured && !s.logged && s.sinceWrite >= 5) {
    out.push("Vault: notes were captured in this session without a daily-log entry since. When the work " +
      "reaches an outcome: `sio-vault log \"<outcome and why it matters>\" --tags <project>`.")
  }
  return out
}

export default Plugin.define({
  id: "vaultitout",
  async setup(ctx) {
    await ctx.session.hook("context", (e: any) => {
      try {
        const s = state(String(e.sessionID ?? ""))
        if (s.context === undefined) s.context = vaultContext()
        e.system.push({ type: "text", text: s.context })
        for (const text of nudges(s)) e.system.push({ type: "text", text })
      } catch { /* never fail a session */ }
    })
    await ctx.tool.hook("execute.after", (e: any) => {
      try {
        const s = state(String(e.sessionID ?? ""))
        s.tools++
        const m = (e.tool === "shell" || e.tool === "bash") ? WRITE.exec(String(e.input?.command ?? "")) : null
        if (m && e.status === "completed") {
          s.sinceWrite = 0
          if (m[1] === "log") s.logged = true
          else { s.captured = true; s.logged = false }
        } else {
          s.sinceWrite++
        }
      } catch { /* never fail a session */ }
    })
    await ctx.shell.hook("create.before", (e: any) => {
      try {
        e.env.VAULTITOUT_ROOT = ROOT
        e.env.PATH = `${ROOT}/bin:${e.env.PATH ?? process.env.PATH ?? ""}`
      } catch { /* never fail a session */ }
    })
  },
})
