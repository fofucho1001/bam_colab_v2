"""Generate a bcrypt hash for AUTH_MODE=password:  python -m lib.hashpw"""
import getpass

import bcrypt

if __name__ == "__main__":
    user = input("Username: ").strip()
    pw = getpass.getpass("Password: ")
    if pw != getpass.getpass("Repeat:   "):
        raise SystemExit("Passwords do not match")
    h = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
    print("\nAdd to ADMIN_USERS in .env (note: $ doubled for docker compose):")
    print(f"{user}:{h.replace('$', '$$')}")
