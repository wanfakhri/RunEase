"""Export the editable draw.io diagrams to PNG with draw.io's viewer library.

The online editor's export dialog is unreliable from an automated browser
(its save flow opens a Google Drive picker), so this helper renders the same
.drawio XML with draw.io's official viewer JS, rasterises the SVG on a canvas
and posts the PNG back to this local server.

Usage:
    python docs/proposal/export_drawio.py
    python docs/proposal/export_drawio.py --open

The local pages are at http://127.0.0.1:8765/erd.html and /flowchart.html.
"""

import argparse
import base64
import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).resolve().parent
DIAGRAMS = BASE / "diagrams"
IMAGES = BASE / "images"
HOST = "127.0.0.1"
PORT = 8765

JOBS = {
    "erd": {"file": "erd.drawio", "title": "RunEase ERD", "scale": 2},
    "flowchart": {"file": "flowchart.drawio", "title": "RunEase Flow", "scale": 2},
}

SAVED = set()

VIEWER = "https://app.diagrams.net/js/viewer-static.min.js"

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Export {title}</title>
<style>
  html, body {{ margin: 0; height: 100%; background: #fff;
                font: 14px/1.4 Helvetica, Arial, sans-serif; }}
  #bar {{ height: 44px; display: flex; align-items: center; gap: 14px;
         padding: 0 16px; background: #0B1220; color: #C9F04C; }}
  #bar b {{ font-weight: 600; }}
  #bar span {{ color: #c9d2e0; font-weight: 400; }}
  #graph {{ position: absolute; left: 0; top: 44px; width: 100%;
           height: calc(100% - 44px); overflow: auto; background: #fff; }}
</style>
</head>
<body>
<div id="bar"><b>RunEase&nbsp;·&nbsp;{title}</b><span id="status">loading viewer…</span></div>
<div id="graph"></div>
<script src="{viewer}"></script>
<script>
const XML = {xml};
const NAME = {name};
const SCALE = {scale};
const statusEl = document.getElementById('status');
const host = document.getElementById('graph');
let viewer = null;

function say(text) {{
  statusEl.textContent = text;
  document.title = text;
}}

function errorText(error) {{
  return (error && (error.stack || error.message)) || String(error);
}}

function renderPng(svg) {{
  const rect = svg.getBoundingClientRect();
  const width = Math.ceil(rect.width || svg.clientWidth || 800);
  const height = Math.ceil(rect.height || svg.clientHeight || 600);
  const clone = svg.cloneNode(true);
  clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
  clone.setAttribute('xmlns:xlink', 'http://www.w3.org/1999/xlink');
  clone.setAttribute('width', width);
  clone.setAttribute('height', height);
  if (!clone.getAttribute('viewBox')) {{
    clone.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
  }}
  const markup = new XMLSerializer().serializeToString(clone);
  const source = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(markup);
  const image = new Image();
  image.onload = function () {{
    try {{
      const canvas = document.createElement('canvas');
      canvas.width = width * SCALE;
      canvas.height = height * SCALE;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.setTransform(SCALE, 0, 0, SCALE, 0, 0);
      ctx.drawImage(image, 0, 0, width, height);
      const data = canvas.toDataURL('image/png');
      fetch('/save?name=' + encodeURIComponent(NAME), {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ data: data, width: width, height: height }})
      }}).then(function (response) {{
        if (!response.ok) throw new Error('HTTP ' + response.status);
        say('saved ' + NAME + '.png');
      }}).catch(function (error) {{
        say('save failed: ' + errorText(error));
      }});
    }} catch (error) {{
      say('raster failed: ' + errorText(error));
    }}
  }};
  image.onerror = function () {{
    say('svg load failed');
  }};
  image.src = source;
}}

function waitFor(getValue, callback, timeout) {{
  const started = Date.now();
  (function poll() {{
    let value = null;
    try {{ value = getValue(); }} catch (error) {{ value = null; }}
    if (value) {{
      callback(value);
    }} else if (Date.now() - started > (timeout || 15000)) {{
      callback(null);
    }} else {{
      setTimeout(poll, 100);
    }}
  }})();
}}

function boot() {{
  try {{
    GraphViewer.languageResources = true;
    const doc = mxUtils.parseXml(XML);
    const node = doc.documentElement;
    viewer = new GraphViewer(host, node, {{
      autoCrop: true,
      border: 24,
      resize: false,
      toolbar: '',
      'check-visible-state': false
    }});
    waitFor(function () {{ return viewer.graph; }}, function (graph) {{
      if (!graph) {{
        say('viewer graph never initialised');
        return;
      }}
      graph.setHtmlLabels(false);
      graph.refresh();
      waitFor(function () {{ return host.querySelector('svg'); }}, function (svg) {{
        if (!svg) {{
          say('no svg rendered');
          return;
        }}
        setTimeout(function () {{
          say('rasterising…');
          renderPng(svg);
        }}, 300);
      }});
    }});
  }} catch (error) {{
    say('viewer failed: ' + errorText(error));
  }}
}}

window.addEventListener('load', boot);
</script>
</body>
</html>
"""


class Handler(BaseHTTPRequestHandler):
    server_version = "RunEaseExport/1.0"

    def log_message(self, fmt, *args):
        print("[http] " + (fmt % args), flush=True)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        key = path.strip("/").replace(".html", "")
        if key in ("", "index"):
            links = "".join(
                '<li><a href="/%s.html">%s</a></li>' % (k, k) for k in JOBS
            )
            body = (
                "<!doctype html><meta charset=utf-8>"
                "<h1>RunEase draw.io export</h1><ul>%s</ul>" % links
            )
            self._send(body.encode("utf-8"), "text/html; charset=utf-8")
            return
        if key in JOBS:
            job = JOBS[key]
            xml = (DIAGRAMS / job["file"]).read_text(encoding="utf-8")
            # SVG <text> rasterises reliably on a canvas; draw.io's HTML
            # labels (foreignObject) cannot be drawn into a canvas. The
            # convertToSvg style makes draw.io render labels as SVG text.
            xml = xml.replace("html=1", "html=1;convertToSvg=1")
            body = PAGE.format(
                title=job["title"],
                xml=json.dumps(xml),
                name=json.dumps(key),
                scale=job["scale"],
                viewer=VIEWER,
            )
            self._send(body.encode("utf-8"), "text/html; charset=utf-8")
            return
        self.send_error(404)

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        name = (query.get("name") or [""])[0]
        if parsed.path != "/save" or name not in JOBS:
            self.send_error(404)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            data = payload.get("data", "")
            if data.startswith("data:"):
                data = data.split(",", 1)[1]
            raw = base64.b64decode(data)
            IMAGES.mkdir(parents=True, exist_ok=True)
            target = IMAGES / (name + ".png")
            target.write_bytes(raw)
            SAVED.add(name)
            print(
                "saved %s (%d bytes, %sx%s)"
                % (target, len(raw), payload.get("width"), payload.get("height")),
                flush=True,
            )
            self._send(b"ok", "text/plain")
            if all(k in SAVED for k in JOBS):
                threading.Thread(target=self.server.shutdown, daemon=True).start()
        except Exception as exc:  # pragma: no cover - reported to the browser
            print("save failed:", exc, flush=True)
            self.send_error(500, str(exc))

    def _send(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", action="store_true", help="print the viewer URLs")
    args = parser.parse_args()
    for key, job in JOBS.items():
        if not (DIAGRAMS / job["file"]).exists():
            raise SystemExit("missing %s" % (DIAGRAMS / job["file"]))
    if args.open:
        for key in JOBS:
            print("http://%s:%d/%s.html" % (HOST, PORT, key))
        return
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print("Serving draw.io export pages on http://%s:%d/" % (HOST, PORT), flush=True)
    for key, job in JOBS.items():
        print("  http://%s:%d/%s.html  -> images/%s.png" % (HOST, PORT, key, key), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()
    missing = [key for key in JOBS if not (IMAGES / (key + ".png")).exists()]
    if missing:
        print("missing:", ", ".join(missing), flush=True)
        raise SystemExit(1)
    print("done", flush=True)


if __name__ == "__main__":
    main()
