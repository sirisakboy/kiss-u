#!/usr/bin/env python3
"""
mb_gate.py — MotorBoy Studio personal-use PIN gate (STRICT).

Keep this file byte-identical in both:
  skills/MotorBoy-ECU/scripts/mb_gate.py
  skills/MotorBoy-Generator/scripts/mb_gate.py

Flow (per the MotorBoy Studio personal-use license):
  1. BEFORE INSTALL (first run): no PIN material yet -> create a PIN
     (interactive double-entry, or MOTORBOY_PIN env for scripted setup).
     The PIN is stored ONLY as salted PBKDF2 hash in the repo-root .env:
         MOTORBOY_PIN_SALT=<hex>
         MOTORBOY_PIN_HASH=<hex>
     .env is gitignored — never commit it, never share it.
  2. BEFORE EVERY USE: the PIN is asked again and verified. Wrong PIN,
     no TTY and no MOTORBOY_PIN, or unreadable .env -> exit 2 (refuse).

Exit codes: this module exits 0 (proceed) or 2 (refuse). It never guesses.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sys
from pathlib import Path

GATE_VERSION = "1.0.0"
ENV_SALT_KEY = "MOTORBOY_PIN_SALT"
ENV_HASH_KEY = "MOTORBOY_PIN_HASH"
PIN_ENV = "MOTORBOY_PIN"
FILE_ENV = "MOTORBOY_ENV_FILE"
PBKDF2_ROUNDS = 120_000
MIN_PIN_LEN = 4


def env_file() -> Path:
    override = os.environ.get(FILE_ENV)
    if override:
        return Path(override)
    here = Path(__file__).resolve().parent
    for cand in (here, *here.parents):
        if (cand / ".git").exists() or (cand / "poolside-skills.yaml").exists():
            return cand / ".env"
    return here / ".env"


def _read_env(path: Path) -> dict:
    data = {}
    if not path.is_file():
        return data
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        data[key.strip()] = val.strip()
    return data


def _derive(pin: str, salt_hex: str) -> bytes:
    return hashlib.pbkdf2_hmac(
        "sha256", pin.encode("utf-8"), bytes.fromhex(salt_hex), PBKDF2_ROUNDS
    )


def _write_env(path: Path, salt_hex: str, hash_hex: str) -> None:
    body = (
        "# MotorBoy Studio PIN gate — SECRET, never share or commit\n"
        f"{ENV_SALT_KEY}={salt_hex}\n"
        f"{ENV_HASH_KEY}={hash_hex}\n"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass


def _prompt_pin(prompt: str) -> str | None:
    pin = os.environ.get(PIN_ENV)
    if pin:
        return pin
    if not sys.stdin.isatty():
        return None
    try:
        import getpass
        return getpass.getpass(prompt)
    except (EOFError, KeyboardInterrupt):
        return None


def _setup(path: Path) -> int:
    print("MotorBoy Studio © — ติดตั้ง PIN ครั้งแรก (before install)", file=sys.stderr)
    pin = _prompt_pin("ตั้ง PIN ใหม่ (อย่างน้อย 4 ตัว): ")
    if pin is None:
        print(
            "REFUSED: ไม่สามารถถาม PIN ได้แบบ non-interactive — "
            f"ตั้ง {PIN_ENV} หรือรันในเทอร์มินัล",
            file=sys.stderr,
        )
        return 2
    if len(pin) < MIN_PIN_LEN:
        print(f"REFUSED: PIN สั้นเกิน (อย่างน้อย {MIN_PIN_LEN} ตัว)", file=sys.stderr)
        return 2
    if not os.environ.get(PIN_ENV) and sys.stdin.isatty():
        again = _prompt_pin("ยืนยัน PIN อีกครั้ง: ")
        if again != pin:
            print("REFUSED: PIN ไม่ตรงกัน", file=sys.stderr)
            return 2
    salt = secrets.token_bytes(16)
    salt_hex = salt.hex()
    hash_hex = _derive(pin, salt_hex).hex()
    _write_env(path, salt_hex, hash_hex)
    print(f"บันทึก PIN (แฮช) แล้ว: {path}", file=sys.stderr)
    return 0


def require_pin() -> None:
    """Gate entry: verify PIN or exit 2. Returns only when unlocked."""
    path = env_file()
    data = _read_env(path)
    if not data.get(ENV_SALT_KEY) or not data.get(ENV_HASH_KEY):
        rc = _setup(path)
        if rc != 0:
            sys.exit(rc)
        data = _read_env(path)
        if not data.get(ENV_HASH_KEY):
            sys.exit(2)

    pin = _prompt_pin("MotorBoy PIN: ")
    if pin is None:
        print(
            "REFUSED: ต้องใช้ PIN ก่อนเรียกใช้ — "
            f"รันในเทอร์มินัล หรือตั้ง {PIN_ENV} (secret) ใน .env/Environment",
            file=sys.stderr,
        )
        sys.exit(2)
    calc = _derive(pin, data[ENV_SALT_KEY])
    expect = bytes.fromhex(data[ENV_HASH_KEY])
    if not hmac.compare_digest(calc, expect):
        print("REFUSED: PIN ผิด — ออกจากเครื่องมือ", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    require_pin()
    print("gate unlocked")
