// Runs Build Buddy's Python (Pyodide) away from the page, so the screen never freezes while it works things out.
// Messages in: {id, name, args}; out: {id, result} or {id, error}, and {step} while it starts, {say}
// while a search runs.
const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const VERSION = "997d86facbea";
let py, call;

async function start() {
  const say = step => postMessage({ step });
  say("Getting Python ready…");
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  const [got, pack] = await Promise.all([
    loadPyodide({ indexURL: PYODIDE }),
    fetch("rules.zip?v=" + VERSION).then(r => { if (!r.ok) throw new Error("rules.zip: " + r.status); return r.arrayBuffer(); }),
  ]);
  py = got;
  say("Reading Arelith's rules…");
  py.unpackArchive(pack, "zip", { extractDir: "/app" });
  const open = py.runPython(`
import sys
sys.path.insert(0, "/app")
import phone
def _open(say):
    it = phone.Phone()
    it.say = say
    return lambda name, args: phone.call(it, name, args)
_open
`);
  call = open(say => postMessage({ say }));
}

const ready = start();
ready.then(() => postMessage({ ready: true }), e => postMessage({ failed: String(e.message || e) }));

onmessage = async ({ data: { id, name, args } }) => {
  try {
    await ready;
    postMessage({ id, result: JSON.parse(call(name, JSON.stringify(args))) });
  } catch (e) {
    const lines = String(e.message || e).trim().split("\n");
    postMessage({ id, error: lines[lines.length - 1].replace(/^\w*(Error|Exception): /, "") });
  }
};
