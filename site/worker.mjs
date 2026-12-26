// Runs the project's own FastAPI app inside a web worker, with no server.
// A worker, because the search blocks its thread for a second a move and the
// page has to stay usable meanwhile.
import { loadPyodide } from "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs";

const say = (stage) => self.postMessage({ stage });

async function start() {
  say("Downloading Python…");
  const pyodide = await loadPyodide();
  say("Loading NumPy and the web framework…");
  await pyodide.loadPackage(["micropip", "numpy", "pydantic", "anyio"]);
  await pyodide.pyimport("micropip").install.callKwargs(["fastapi==0.141.1", "unlzw3==0.2.3"], {});
  say("Starting the engine…");
  const [code, bridge] = await Promise.all(["connect4.zip", "bridge.py"].map(download));
  pyodide.unpackArchive(await code.arrayBuffer(), "zip", { extractDir: "/app" });
  await pyodide.runPythonAsync(await bridge.text());
  return pyodide.globals.get("request");
}

async function download(name) {
  const response = await fetch(new URL(name, import.meta.url));
  if (!response.ok) throw new Error(`Could not download ${name} (HTTP ${response.status}).`);
  return response;
}

const ready = start();
ready.then(() => self.postMessage({ ready: true }), (error) => {
  console.error(error);
  self.postMessage({ failed: true });
});

// One at a time: the app would normally queue rival requests on a game's lock,
// and a lock that is waited on in a single-threaded program never opens.
let last = ready;
self.onmessage = ({ data: { id, method, path, body } }) => {
  last = last.catch(() => {}).then(async () => {
    try {
      const request = await ready;
      const [status, text] = (await request(method, path, body)).toJs();
      self.postMessage({ id, status, text });
    } catch (error) {
      self.postMessage({ id, status: 500, text: JSON.stringify({ detail: String(error) }) });
    }
  });
};
