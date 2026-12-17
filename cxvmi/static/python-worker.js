"use strict";

// This pinned version has a classic worker loader.
const PYODIDE_INDEX = "https://cdn.jsdelivr.net/pyodide/v0.29.0/full/";
let runtime;
let loading;

function bytes(encoded) {
  return Uint8Array.from(atob(encoded), (character) => character.charCodeAt(0));
}

function importAsset(assets, name) {
  const blob = new Blob([bytes(assets[name])], {type: "text/javascript"});
  const url = URL.createObjectURL(blob);
  try {
    importScripts(url);
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function startRuntime({assets, source}) {
  let options = {indexURL: PYODIDE_INDEX};
  if (assets) {
    const index = "https://cxvmi.invalid/pyodide/";
    const media = {"pyodide.asm.wasm": "application/wasm", "python_stdlib.zip": "application/zip"};
    // The classic loader expects URLs. Serve its two binary requests from the page bundle.
    self.fetch = async (resource) => {
      const url = resource?.url ?? String(resource);
      const file = url.startsWith(index) && url.slice(index.length);
      if (!Object.hasOwn(media, file)) throw new Error("Missing embedded Python asset.");
      return new Response(bytes(assets[file]), {headers: {"Content-Type": media[file]}});
    };
    importAsset(assets, "pyodide.asm.js");
    importAsset(assets, "pyodide.js");
    options = {
      indexURL: index,
      lockFileContents: new TextDecoder().decode(bytes(assets["pyodide-lock.json"])),
      lockFileBaseUrl: index,
    };
  } else {
    importScripts(PYODIDE_INDEX + "pyodide.js");
  }
  const python = await loadPyodide(options);
  python.runPython(source);
  python.runPython(`
import json

def _cxvmi_web_run(request):
    try:
        return json.dumps(simulate_browser_request(json.loads(request)), allow_nan=False)
    except (KeyError, TypeError, ValueError, OverflowError) as exc:
        return json.dumps({"error": str(exc)})
`);
  return python;
}

self.onmessage = async ({data}) => {
  try {
    if (!runtime) {
      loading ??= startRuntime(data);
      runtime = await loading;
    }
    self.postMessage({phase: "tracking"});
    const run = runtime.globals.get("_cxvmi_web_run");
    try {
      self.postMessage({result: JSON.parse(run(JSON.stringify(data.request)))});
    } finally {
      run.destroy();
    }
  } catch (error) {
    loading = undefined;
    self.postMessage({error: error.message});
  }
};
