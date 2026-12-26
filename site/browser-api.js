"use strict";
// Loaded before app.js on the hosted demo only. It answers app.js's requests to
// /api from Python running in a worker, so app.js itself is the shipped file.
{
  const note = document.createElement("p");
  note.id = "demo-note";
  note.className = "tagline";
  note.setAttribute("role", "status");
  document.querySelector("header").appendChild(note);

  const waiting = new Map();
  const worker = new Worker(new URL("worker.mjs", document.baseURI), { type: "module" });
  let nextId = 0;

  const fail = () => {
    note.textContent = "The demo could not start. Reload the page to try again, or use a recent version "
      + "of Chrome, Edge, Firefox or Safari.";
    for (const { reject } of waiting.values()) reject(new Error("The demo could not start."));
    waiting.clear();
  };
  worker.onerror = fail;
  worker.onmessage = ({ data }) => {
    if (data.stage) note.textContent = `${data.stage} The first visit takes a few seconds.`;
    else if (data.failed) fail();
    else if (data.ready) {
      note.textContent = "Live demo: the project's own Python code is running in your browser, with no "
        + "server. It searches less deeply here than on a computer, and reloading the page clears your games. ";
      const code = document.createElement("a");
      code.href = "https://github.com/harshagarwalnyu/Connect-4-Glass-Box";
      code.textContent = "See the code on GitHub";
      code.style.color = "inherit";
      note.append(code);
    } else {
      waiting.get(data.id)?.resolve(new Response(data.text, { status: data.status }));
      waiting.delete(data.id);
    }
  };

  const realFetch = window.fetch.bind(window);
  window.fetch = (path, options = {}) => {
    if (typeof path !== "string" || !path.startsWith("/api/")) return realFetch(path, options);
    return new Promise((resolve, reject) => {
      const id = nextId++;
      waiting.set(id, { resolve, reject });
      worker.postMessage({ id, method: options.method ?? "GET", path, body: options.body ?? null });
    });
  };
}
