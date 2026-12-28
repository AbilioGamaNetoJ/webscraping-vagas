"""Lightweight local HTTP sidecar for safe LaTeX -> PDF compilation."""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", "8085"))
MAX_TEX_BYTES = 2 * 1024 * 1024  # 2 MB
COMPILE_TIMEOUT_SECONDS = 30


def _extract_pdf_metrics(pdf_path: str) -> tuple[int, str]:
    """Return (page_count, extracted_text) using poppler pdfinfo + pdftotext."""
    page_count = 1
    try:
        info = subprocess.run(
            ["pdfinfo", pdf_path],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        match = re.search(r"^Pages:\s+(\d+)", info.stdout, re.MULTILINE)
        if match:
            page_count = int(match.group(1))
    except Exception:
        pass

    extracted_text = ""
    try:
        txt = subprocess.run(
            ["pdftotext", "-enc", "UTF-8", pdf_path, "-"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        if txt.returncode == 0:
            extracted_text = txt.stdout
    except Exception:
        pass

    return page_count, extracted_text


def compile_latex(tex_source: str, passes: int = 2) -> dict:
    """Compile LaTeX source with -no-shell-escape inside an isolated temp dir."""
    passes = max(1, min(int(passes), 3))

    with tempfile.TemporaryDirectory(prefix="latex_compile_") as tmpdir:
        tex_path = os.path.join(tmpdir, "document.tex")
        pdf_path = os.path.join(tmpdir, "document.pdf")
        log_path = os.path.join(tmpdir, "document.log")

        with open(tex_path, "w", encoding="utf-8") as f:
            f.write(tex_source)

        last_stdout = ""
        last_stderr = ""
        for _ in range(passes):
            proc = subprocess.run(
                [
                    "pdflatex",
                    "-no-shell-escape",
                    "-interaction=nonstopmode",
                    "-halt-on-error",
                    f"-output-directory={tmpdir}",
                    tex_path,
                ],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=COMPILE_TIMEOUT_SECONDS,
                check=False,
            )
            last_stdout = proc.stdout or ""
            last_stderr = proc.stderr or ""
            if proc.returncode != 0:
                log_tail = ""
                if os.path.exists(log_path):
                    with open(log_path, encoding="utf-8", errors="replace") as lf:
                        log_tail = lf.read()[-4000:]
                return {
                    "ok": False,
                    "error": "Falha ao compilar LaTeX com pdflatex.",
                    "log": (log_tail or last_stdout[-4000:] or last_stderr[-2000:]).strip(),
                }

        if not os.path.exists(pdf_path):
            return {
                "ok": False,
                "error": "pdflatex finalizou sem gerar PDF.",
                "log": last_stdout[-4000:].strip(),
            }

        with open(pdf_path, "rb") as pf:
            pdf_bytes = pf.read()

        page_count, extracted_text = _extract_pdf_metrics(pdf_path)

        return {
            "ok": True,
            "pdf_base64": base64.b64encode(pdf_bytes).decode("ascii"),
            "page_count": page_count,
            "extracted_text": extracted_text,
            "extracted_chars": len(extracted_text.strip()),
        }


class LatexHandler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:
        if self.path == "/health":
            proc = subprocess.run(
                ["pdflatex", "--version"],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            first_line = (proc.stdout or "").splitlines()[0] if proc.stdout else "unknown"
            self._send_json(200, {"status": "ok", "engine": "pdflatex", "version": first_line})
            return
        self._send_json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if self.path != "/compile":
            self._send_json(404, {"error": "Not found"})
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0 or content_length > MAX_TEX_BYTES:
            self._send_json(400, {"ok": False, "error": "Payload inválido ou maior que 2MB."})
            return

        try:
            body = json.loads(self.rfile.read(content_length).decode("utf-8"))
        except Exception:
            self._send_json(400, {"ok": False, "error": "JSON inválido."})
            return

        tex_source = body.get("tex")
        if not isinstance(tex_source, str) or not tex_source.strip():
            self._send_json(400, {"ok": False, "error": "Campo 'tex' obrigatório."})
            return

        passes = body.get("passes", 2)
        try:
            result = compile_latex(tex_source, passes=passes)
        except subprocess.TimeoutExpired:
            self._send_json(504, {"ok": False, "error": "Timeout ao compilar LaTeX."})
            return
        except Exception as exc:
            self._send_json(500, {"ok": False, "error": str(exc)})
            return

        self._send_json(200 if result.get("ok") else 422, result)


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), LatexHandler)
    print(f"LaTeX compiler listening on http://{HOST}:{PORT}", flush=True)
    server.serve_forever()
