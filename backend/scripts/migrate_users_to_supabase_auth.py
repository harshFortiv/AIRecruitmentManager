"""Create Supabase Auth accounts for existing Fortiv users and link their profiles.

Run from the repository root after applying the migration:
    python -m backend.scripts.migrate_users_to_supabase_auth

Each existing local user is prompted for a new Supabase password because the old
PBKDF2 hashes cannot be imported as Supabase passwords or reversed.
"""
from __future__ import annotations

from getpass import getpass

from supabase import create_client

from backend.app.core.config import SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
from backend.app.database.connection import SessionLocal
from backend.app.models.entities import User


def main() -> None:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise SystemExit("Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY in the backend environment.")

    admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY).auth.admin
    with SessionLocal() as db:
        pending = db.query(User).filter(User.supabase_auth_id.is_(None)).order_by(User.id).all()
        if not pending:
            print("All existing Fortiv users are already linked to Supabase Auth.")
            return

        print(f"Found {len(pending)} existing user profile(s) to migrate.")
        print("Set a new Supabase password for each user. Existing password hashes cannot be migrated as plaintext.")
        for user in pending:
            print(f"\nUser: {user.name} <{user.email}> | role={user.role}")
            password = getpass("New Supabase password (minimum 12 characters): ")
            confirm = getpass("Confirm password: ")
            if len(password) < 12 or password != confirm:
                print("Skipped: password must be at least 12 characters and both entries must match.")
                continue

            created_id = None
            try:
                result = admin.create_user({
                    "email": user.email,
                    "password": password,
                    "email_confirm": True,
                    "user_metadata": {"name": user.name},
                })
                auth_user = result.user
                if auth_user is None:
                    raise RuntimeError("Supabase did not return the new Auth user.")
                created_id = str(auth_user.id)
                user.supabase_auth_id = created_id
                # Keep the legacy hash for rollback/audit compatibility; it is no longer used to sign in.
                db.commit()
                print(f"Linked successfully: {user.email}")
            except Exception as exc:
                db.rollback()
                if created_id:
                    try:
                        admin.delete_user(created_id)
                    except Exception:
                        pass
                print(f"Could not migrate {user.email}: {type(exc).__name__}. No local profile was changed.")

    print("\nMigration finished. Verify all user profiles have supabase_auth_id before disabling legacy credentials.")


if __name__ == "__main__":
    main()
