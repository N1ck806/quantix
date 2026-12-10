"""Launch Quantix: Flask site, cloudflared tunnel and the Telegram bot.

The tunnel gives the mini app a public HTTPS origin (Telegram refuses plain
HTTP for Web Apps).  The bot is started in a separate process with the same
SQLite database and the tunnel URL in ``PUBLIC_BASE_URL``.
"""
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path
from queue import Empty, Queue

PROJECT_ROOT = Path(__file__).resolve().parent
os.chdir(PROJECT_ROOT)

try:
    from dotenv import load_dotenv

    load_dotenv(PROJECT_ROOT / ".env")
except Exception:  # pragma: no cover - dotenv is an optional convenience
    pass

from werkzeug.serving import make_server  # noqa: E402

from app import create_app  # noqa: E402  (must load .env first)

HOST = "127.0.0.1"
PORT = int(os.environ.get("PORT", "8001") or 8000)
LOCAL_URL = f"http://{HOST}:{PORT}"
BOT_USERNAME = (os.environ.get("TELEGRAM_BOT_USERNAME") or "matrixs_solver_bot").lstrip("@")
TUNNEL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)

app = create_app()


def _port_in_use() -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.4)
        return sock.connect_ex((HOST, PORT)) == 0


def _internet_available() -> bool:
    import socket
    try:
        socket.getaddrinfo("api.telegram.org", 443)
        return True
    except Exception:
        return False


def _find_cloudflared() -> Path | None:
    candidates: list[Path] = []
    configured = (os.environ.get("CLOUDFLARED_PATH") or "").strip().strip('"')
    if configured:
        candidates.append(Path(configured))
    found = shutil.which("cloudflared")
    if found:
        candidates.append(Path(found))
    candidates.extend(
        [
            Path(r"C:\Program Files (x86)\cloudflared\cloudflared.exe"),
            Path(r"C:\Program Files\cloudflared\cloudflared.exe"),
            PROJECT_ROOT / "cloudflared.exe",
            PROJECT_ROOT / "bin" / "cloudflared.exe",
        ]
    )
    for candidate in candidates:
        try:
            if candidate.is_file():
                return candidate
        except OSError:
            continue
    return None


def _pump_output(stream, queue: Queue) -> None:
    try:
        for line in iter(stream.readline, ""):
            queue.put(line.rstrip())
    finally:
        try:
            stream.close()
        except Exception:
            pass


def _start_cloudflared(executable: Path, protocol: str | None = None):
    command = [
        str(executable),
        "tunnel",
        "--url",
        LOCAL_URL,
        "--no-autoupdate",
    ]
    if protocol:
        command.extend(["--protocol", protocol])
    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        creationflags=CREATE_NO_WINDOW,
    )
    output: Queue = Queue()
    threading.Thread(
        target=_pump_output,
        args=(process.stdout, output),
        name="cloudflared-output",
        daemon=True,
    ).start()
    return process, output


def _wait_for_tunnel(process, output: Queue, timeout: float = 35.0) -> str:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if process.poll() is not None:
            return ""
        try:
            line = output.get(timeout=0.5)
        except Empty:
            continue
        match = TUNNEL_RE.search(line)
        if match:
            return match.group(0)
        lowered = line.lower()
        if "err" in lowered or "warn" in lowered or "failed" in lowered:
            print(f"[tunnel] {line}")
    return ""


def _open_tunnel(executable: Path):
    # QUIC is the default and is usually fastest; HTTP/2 is a reliable
    # fallback on networks that block UDP.
    for protocol in (None, "http2"):
        process, output = _start_cloudflared(executable, protocol)
        url = _wait_for_tunnel(process, output)
        if url:
            return process, url
        _stop_process(process)
        if protocol is None:
            print("[tunnel] QUIC не сработал, пробую HTTP/2...")
    return None, ""


def _start_bot(public_url: str):
    env = os.environ.copy()
    env["PUBLIC_BASE_URL"] = public_url or ""
    env["PYTHONUNBUFFERED"] = "1"
    return subprocess.Popen(
        [sys.executable, "-m", "bot"],
        cwd=str(PROJECT_ROOT),
        env=env,
    )


def _stop_process(process, name: str = "process") -> None:
    if process is None or process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=6)
        return
    except Exception:
        pass
    try:
        subprocess.run(
            ["taskkill", "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=CREATE_NO_WINDOW,
        )
    except Exception:
        print(f"[run] Не удалось остановить {name} (PID {process.pid}).")


def _wait_for_site(timeout: float = 15.0) -> bool:
    from urllib.request import urlopen

    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urlopen(f"{LOCAL_URL}/health", timeout=1.5) as response:
                if response.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def _print_links(public_url: str) -> None:
    print()
    print("=" * 68)
    print("  Quantix запущен")
    print("=" * 68)
    print(f"  Сайт локально: {LOCAL_URL}")
    if public_url:
        print(f"  Сайт публично: {public_url}")
        print(f"  Мини-апп:      {public_url}/telegram/app")
    else:
        print("  Сайт публично: — (туннель не поднялся)")
        print("  Мини-апп:      — (нужен публичный HTTPS-адрес)")
    print(f"  Бот:           https://t.me/{BOT_USERNAME}")
    print(f"  Настройки:     {LOCAL_URL}/settings")
    print("=" * 68)
    print("  Ctrl+C — остановить сайт, туннель и бота")
    print()


def main() -> int:
    # Keep the banner and tunnel URL visible even when stdout is redirected.
    try:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:
        pass

    print("=" * 68)
    print("  Quantix — сайт + Telegram-бот")
    print("=" * 68)

    if _port_in_use():
        print(
            f"Порт {PORT} уже занят. Остановите другой процесс или задайте PORT "
            "в окружении."
        )
        return 1

    server = make_server(HOST, PORT, app, threaded=True)
    server_thread = threading.Thread(
        target=server.serve_forever,
        name="quantix-flask",
        daemon=True,
    )
    server_thread.start()

    if not _wait_for_site():
        print("Flask не отвечает на /health. Проверьте журнал выше.")
        server.shutdown()
        server.server_close()
        return 1

    public_url = ""
    tunnel_process = None
    bot_process = None
    if not _internet_available():
        print("[run] Нет интернета — cloudflared и бот отключены. Сайт работает локально.")
    else:
        cloudflared = _find_cloudflared()
        if cloudflared:
            print("[tunnel] Запускаю cloudflared quick tunnel...")
            tunnel_process, public_url = _open_tunnel(cloudflared)
            if public_url:
                app.config["PUBLIC_BASE_URL"] = public_url
                print(f"[tunnel] Готово: {public_url}")
            else:
                print(
                    "[tunnel] Публичный URL не получен. Сайт работает локально, "
                    "мини-апп в Telegram будет недоступен."
                )
        else:
            print(
                "[tunnel] cloudflared не найден. Установите его или задайте "
                "CLOUDFLARED_PATH в .env. Сайт работает локально."
            )

        bot_process = _start_bot(public_url)
    _print_links(public_url)

    bot_process = locals().get("bot_process", None)
    bot_reported = False
    tunnel_reported = False
    try:
        while True:
            if not server_thread.is_alive():
                print("[flask] Сервер неожиданно остановился.")
                break
            if bot_process is not None and bot_process.poll() is not None and not bot_reported:
                print(
                    f"[bot] Процесс завершился (код {bot_process.returncode}). "
                    "Сайт продолжает работать."
                )
                bot_reported = True
            if (
                tunnel_process is not None
                and tunnel_process.poll() is not None
                and not tunnel_reported
            ):
                print(
                    "[tunnel] cloudflared завершился — публичный URL больше не работает."
                )
                tunnel_reported = True
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[run] Останавливаю...")
    finally:
        _stop_process(bot_process, "бот")
        _stop_process(tunnel_process, "cloudflared")
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=5)
        print("[run] Готово.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
