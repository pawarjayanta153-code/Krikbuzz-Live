"""Local-only administrator role management for an existing verified account."""
from storage import db, q, url, path
from pathlib import Path
if not url and not Path(path).is_file():
    raise SystemExit("Start server first")
email = input("Your existing account email: ").strip().lower()
role = input("Type admin to grant or fan to revoke: ").strip()
if role not in ("admin","fan"):
    raise SystemExit("No change")
with db:
    q("BEGIN")
    if q("UPDATE users SET role=? WHERE email=?", (role,email)).rowcount != 1:
        raise SystemExit("Account not found")
    q("DELETE FROM sessions WHERE email=?", (email,))
    q("COMMIT")
print("Role changed. Sign in again.")
