#!/usr/bin/env python3
"""The OpenCode adapter itself (R-PLUG-024): the shipped hosts/opencode/specitout/server.ts, loaded in a JavaScript
runtime with a stand-in plugin host and given the inputs OpenCode 2 passes. test_policy_guard.py calls policy.py
directly and cannot see a fault in the adapter's own reading of a tool's input.

    python3 tests/test_opencode_adapter.py

Skipped, with a note, when neither node nor bun on the PATH can load a TypeScript module.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHIPPED = ROOT / "hosts/opencode/specitout/server.ts"
TMP = Path(tempfile.mkdtemp()).resolve()
fails = 0

# The stand-in host: registers the adapter's hooks, then replays calls. A `run` list records the tools that ran.
HARNESS = """
import { readFileSync } from "node:fs"
const { version, directory, calls } = JSON.parse(readFileSync(0, "utf8"))
const mod = await import("./server.ts")
const hooks = {}
const on = (kind) => ({ hook: async (name, fn) => { hooks[`${kind}.${name}`] = fn } })
let before, after
if (version === 2) {
  await mod.default.setup({ location: { directory }, tool: on("tool"), shell: on("shell"), session: on("session") })
  before = (c) => hooks["tool.execute.before"]({ tool: c.tool, input: c.input, sessionID: c.session, agent: "build" })
  after = (c) => hooks["tool.execute.after"]({ tool: c.tool, input: c.input, sessionID: c.session, agent: "build", status: "completed" })
} else {
  const h = await mod.server({ directory })
  before = (c) => h["tool.execute.before"]({ tool: c.tool, sessionID: c.session }, { args: c.input })
  after = (c) => h["tool.execute.after"]({ tool: c.tool, sessionID: c.session, args: c.input }, {})
}
const out = []
for (const c of calls) {
  try { await before(c); await after(c); out.push({ ran: true }) }
  catch (e) { out.push({ ran: false, isError: e instanceof Error, message: e.message }) }
}
console.log(JSON.stringify(out))
"""


def expect(name, cond, res=None):
    global fails
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f"  -> {res}"))
    fails += 0 if cond else 1


def runtime():
    """The first runtime on the PATH that loads a TypeScript module. The probe is a module of its own, so that a
    fault in the adapter fails the test instead of skipping it."""
    (TMP / "probe.ts").write_text("const n: number = 1\nconsole.log(`loads ${n}`)\n")
    for name in ("node", "bun"):
        exe = shutil.which(name)
        if exe:
            r = subprocess.run([exe, str(TMP / "probe.ts")], capture_output=True, text=True, timeout=60)
            if r.returncode == 0 and "loads 1" in r.stdout:
                return exe
    return None


JS = runtime()
if JS is None:
    print("SKIPPED: no JavaScript runtime on the PATH loads TypeScript (node 22.18 or later, or bun)")
    shutil.rmtree(TMP, ignore_errors=True)
    sys.exit(0)

host = TMP / "host"
(host / "node_modules/@opencode/plugin").mkdir(parents=True)
(host / "node_modules/@opencode/plugin/package.json").write_text('{"name": "@opencode/plugin", "type": "module", "main": "index.js"}')
(host / "node_modules/@opencode/plugin/index.js").write_text("export const Plugin = { define: (p) => p }\n")
(host / "package.json").write_text('{"type": "module"}')
shutil.copy(SHIPPED, host / "server.ts")                # the shipped bytes, beside the stand-in `@opencode/plugin`
(host / "harness.mjs").write_text(HARNESS)

PROJ, OUTSIDE = TMP / "project", TMP / "outside"
(PROJ / ".specitout").mkdir(parents=True); (PROJ / "src").mkdir(); (PROJ / "docs/app").mkdir(parents=True); OUTSIDE.mkdir()
(PROJ / ".specitout/sdd.json").write_text(json.dumps({"kind": "implementation", "implementation": {"profiles": ["impl-common"]}}))
(PROJ / ".specitout/docs.json").write_text(json.dumps({"docs": "docs", "tiers": {"specification": {"source": "spec", "docs_prefix": "app/"}}}))
(PROJ / "docs/app/page.md").write_text("generated\n")
(PROJ / "src/a.py").write_text("a = 1\n")
GEN, GENREL, SRC = str(PROJ / "docs/app/page.md"), "docs/app/page.md", "src/a.py"


def run(calls, directory=PROJ, cwd=None, version=2, home=None):
    """Replay (tool, input) calls in one session; the process's own folder is not the session's unless `cwd` says so."""
    env = {**os.environ, "SPECITOUT_PLUGIN_ROOT": str(ROOT), "CLAUDE_PLUGIN_DATA": str(TMP / "data")}
    env.pop("SPECITOUT_DATA", None)
    if home:
        env["HOME"] = str(home)
    spec = {"version": version, "directory": str(directory),
            "calls": [{"tool": t, "input": i, "session": f"v{version}"} for t, i in calls]}
    r = subprocess.run([JS, str(host / "harness.mjs")], input=json.dumps(spec), capture_output=True, text=True,
                       cwd=cwd or OUTSIDE, env=env, timeout=120)
    if r.returncode:
        expect("the shipped server.ts loads and answers", False, r.stderr[-600:])
        return [{"ran": None, "message": ""} for _ in calls]
    return json.loads(r.stdout)


def guard_reason(path):
    r = subprocess.run([sys.executable, str(ROOT / "scripts/policy.py"), "guard", "--edit", str(path), "--session", "direct",
                        "--cwd", str(PROJ)], capture_output=True, text=True, env={**os.environ, "CLAUDE_PLUGIN_DATA": str(TMP / "data")})
    return json.loads(r.stdout)["reason"]


def patch(*lines):
    return {"patchText": "\n".join(["*** Begin Patch", *lines, "*** End Patch"])}


reason = guard_reason(GEN)
expect("the fixture page is one the guard refuses", "generated" in (reason or ""), reason)
refused = lambda r: r["ran"] is False and r["isError"] and r["message"] == reason
UPD = ["@@", "-a = 1", "+a = 2"]

# R-PLUG-024 TC-1 (C1, C2, C3, C5): the refusals
cases = [
    ("edit with `path`", "edit", {"path": GEN, "oldString": "g", "newString": "h"}),
    ("edit with `filePath`", "edit", {"filePath": GEN, "oldString": "g", "newString": "h"}),
    ("edit with a relative `path`", "edit", {"path": GENREL}),
    ("write with `path`", "write", {"path": GEN, "content": "x"}),
    ("write with `filePath`", "write", {"filePath": GEN, "content": "x"}),
    ("write with a relative `path`", "write", {"path": "./src/../" + GENREL, "content": "x"}),
    ("`path` before `filePath`", "edit", {"filePath": str(OUTSIDE / "x"), "path": GEN}),
    ("an empty `path` is not set", "edit", {"path": "", "filePath": GEN}),
    ("patch updating the page", "patch", patch(f"*** Update File: {GENREL}", *UPD)),
    ("patch adding a page", "patch", patch(f"*** Add File: {GEN}", "+x")),
    ("patch deleting the page", "patch", patch(f"*** Delete File: {GENREL}")),
    ("patch whose second file is the page", "patch",
     patch(f"*** Add File: {OUTSIDE}/new.txt", "+x", f"*** Update File: {GENREL}", *UPD)),
    ("patch moving a file onto the page", "patch",
     patch(f"*** Update File: {OUTSIDE}/old.txt", f"*** Move to: {GENREL}", *UPD)),
    ("patch with CRLF line ends", "patch",
     {"patchText": patch(f"*** Update File: {GENREL}", *UPD)["patchText"].replace("\n", "\r\n")}),
]
for (name, _, _), r in zip(cases, run([(t, i) for _, t, i in cases])):
    expect(f"refused with the guard's reason: {name}", refused(r), r)
r = run([("edit", {"path": "~/project/" + GENREL})], home=TMP)[0]
expect("refused with the guard's reason: a path under `~`, as OpenCode expands it", refused(r), r)

# TC-1: the same tools on an ordinary file, before and after its policies are loaded
ordinary = [("edit", {"path": SRC}), ("write", {"path": str(PROJ / SRC), "content": "x"}), ("patch", patch(f"*** Update File: {SRC}", *UPD))]
res = run(ordinary + [("shell", {"command": "sio-policy need impl-common"})] + ordinary)
expect("a source edit is refused until its policy is loaded",
       all(r["ran"] is False and "sio-policy need impl-common" in r["message"] for r in res[:3]), res[:3])
expect("the same edit, write and patch are allowed once it is", all(r["ran"] for r in res[3:]), res[3:])
r = run([("patch", patch(f"*** Update File: {SRC}", "@@", f"+*** Update File: {GENREL}"))])[0]
expect("a header inside an added line is text, not a target", r["ran"] is True, r)

# TC-2 (C4): an input shape the adapter does not know
unknown = [("edit", {"target": "x"}), ("write", {"content": "x", "target": "x"}), ("patch", {"diff": "x"}),
           ("patch", {"patchText": "no headers"}), ("edit", {})]
res = run(unknown)
for (tool, inp), r in zip(unknown, res):
    expect(f"inside a project `{tool}` with {sorted(inp)} is refused, naming the tool and the keys",
           r["ran"] is False and f"`{tool}`" in r["message"] and all(k in r["message"] for k in inp), r)
expect("a folder below the project's root is inside it", run(unknown[:1], directory=PROJ / "src")[0]["ran"] is False)
expect("outside a project the same calls are allowed", all(r["ran"] for r in run(unknown, directory=OUTSIDE)))
expect("a tool that edits nothing is not asked for a path", run([("read", {"target": "x"})])[0]["ran"] is True)

# OpenCode 1.x: the same reading, through its own hook names
res = run([("edit", {"filePath": GENREL}), ("edit", {"target": "x"})], version=1)
expect("OpenCode 1: a relative `filePath` is refused", refused(res[0]), res[0])
expect("OpenCode 1: an unknown input is refused", res[1]["ran"] is False and "target" in res[1]["message"], res[1])

shutil.rmtree(TMP, ignore_errors=True)
print(f"{'all passed' if not fails else f'{fails} failed'}")
sys.exit(1 if fails else 0)
