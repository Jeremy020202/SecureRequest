"""Genera secretos locales sin imprimirlos y sin sobrescribir configuraciones."""
from pathlib import Path
from secrets import token_hex

path = Path(__file__).resolve().parent / ".env"
try:
    with path.open("x", encoding="ascii") as config:
        for name in ("SECRET_KEY", "POSTGRES_PASSWORD", "APP_DB_PASSWORD"):
            config.write(f"{name}={token_hex(32)}\n")
except FileExistsError:
    print(".env ya existe; se conserva.")
else:
    print(".env generado. No lo compartas ni lo subas a GitHub.")
