"""Production entry point.

Hosting services (Render, Railway, Fly.io, ...) run this file with
gunicorn:  gunicorn wsgi:app

The local tunnel + bot launcher is run.py. This file starts only
the Flask site.
"""
import gzip
import io
from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402

app = create_app()


class _GzipMiddleware:
    """Lightweight gzip for text responses when the client accepts it."""

    def __init__(self, app):
        self.app = app

    def __call__(self, environ, start_response):
        accept = environ.get("HTTP_ACCEPT_ENCODING", "")
        if "gzip" not in accept.lower():
            return self.app(environ, start_response)

        captured = {}

        def _start(status, headers, exc_info=None):
            captured["status"] = status
            captured["headers"] = list(headers)
            return []

        body = b"".join(self.app(environ, _start))
        status = captured["status"]
        headers = captured["headers"]
        ctype = next((v for k, v in headers if k.lower() == "content-type"), "")
        if (
            "text/" in ctype
            or "application/json" in ctype
            or "application/javascript" in ctype
            or "image/svg+xml" in ctype
        ) and len(body) >= 512:
            gz = gzip.compress(body, compresslevel=5)
            # replace content-length / encoding headers
            new_headers = [(k, v) for k, v in headers if k.lower() not in ("content-length", "content-encoding")]
            new_headers.append(("Content-Encoding", "gzip"))
            new_headers.append(("Content-Length", str(len(gz))))
            new_headers.append(("Vary", "Accept-Encoding"))
            start_response(status, new_headers)
            return [gz]
        start_response(status, headers)
        return [body]


app.wsgi_app = _GzipMiddleware(app.wsgi_app)

if __name__ == "__main__":
    import os

    port = int(os.environ.get("PORT", "8000") or 8000)
    app.run(host="0.0.0.0", port=port)
