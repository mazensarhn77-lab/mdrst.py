/* Same-origin worker avoids blob-worker restrictions in some mobile browsers. */
importScripts('https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.js');
const PYODIDE_BASE = 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
let pyodidePromise = loadPyodide({ indexURL: PYODIDE_BASE });
pyodidePromise.then(() => postMessage({ type: 'ready' }))
  .catch(error => postMessage({ type: 'load-error', message: String(error) }));
onmessage = async event => {
  const { id, code } = event.data;
  try {
    const pyodide = await pyodidePromise;
    pyodide.setStdout({ batched: text => postMessage({ type: 'output', id, text }) });
    pyodide.setStderr({ batched: text => postMessage({ type: 'output', id, text }) });
    await pyodide.runPythonAsync(code);
    postMessage({ type: 'done', id });
  } catch (error) {
    postMessage({ type: 'error', id, message: String(error) });
  }
};
