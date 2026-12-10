"""Production entry point.

Hosting services (Render, Railway, Fly.io, ...) run this file with
gunicorn:  gunicorn wsgi:app

The local tunnel + bot launcher is run.py. This file starts only
the Flask site.
"""
from dotenv import load_dotenv

load_dotenv()

from app import create_app  # noqa: E402

app = create_app()

if __name__ == "__main__":
    import os

    port = int(os.environ.get("PORT", "8000") or 8000)
    app.run(host="0.0.0.0", port=port)
