"""Local-only administrator role management for an existing verified account."""
import os, sqlite3
from pathlib import Path
path = Path(os.getenv("DB",Path(__file__).with_name("match.db")))
if not path.is_file():
    raise SystemExit("Start the app and register your account first.")
email = input("Your existing account email: ").strip().lower()
role = input("Type admin to grant or fan to revoke: ").strip()
if role not in ("admin","fan"):
    raise SystemExit("No change")
with sqlite3.connect(path) as db:
    if db.execute("UPDATE users SET role=? WHERE email=?", (role,email)).rowcount != 1:
        raise SystemExit("Account not found")
    db.execute("DELETE FROM sessions WHERE email=?", (email,))
print("Role changed. Sign in again.")
