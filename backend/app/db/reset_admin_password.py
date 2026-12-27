import asyncio
import getpass
import os
import sys
from typing import Tuple
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.security import get_password_hash, validate_password_strength
from app.db.session import AsyncSessionLocal, engine
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.user_repository import UserRepository

TARGET_ADMIN_ID = "usr-admin-01"
TARGET_ADMIN_EMAIL = "admin@egov.gov.in"
ADMIN_RESET_PASSWORD_ENV = "ADMIN_RESET_PASSWORD"


async def reset_admin_password_in_db(
    db: AsyncSession,
    new_password: str,
    input_mechanism: str = "backend_cli_getpass",
) -> None:
    """
    Strictly reset the bcrypt password hash for the seeded primary admin account
    (usr-admin-01 / admin@egov.gov.in) without mutating role, status, email, or OAuth links.
    """
    validate_password_strength(new_password)

    stmt = select(User).where(
        User.id == TARGET_ADMIN_ID,
        func.lower(User.email) == TARGET_ADMIN_EMAIL,
    )
    result = await db.execute(stmt)
    matched_users = list(result.scalars().all())

    if len(matched_users) != 1:
        await db.rollback()
        raise LookupError(
            f"Expected exactly 1 record for {TARGET_ADMIN_ID} ({TARGET_ADMIN_EMAIL}), found {len(matched_users)}."
        )

    admin = matched_users[0]
    admin_id = admin.id
    admin_email = admin.email

    if admin.role != "admin":
        await db.rollback()
        raise PermissionError(
            f"Refusing password reset: account {admin_id} does not hold role='admin'."
        )
    if not admin.is_active:
        await db.rollback()
        raise PermissionError(
            f"Refusing password reset: admin account {admin_id} is inactive."
        )

    password_hash = get_password_hash(new_password)
    if not password_hash.startswith("$2b$12$"):
        await db.rollback()
        raise RuntimeError("Password hash did not use expected bcrypt 12-round format.")

    user_repo = UserRepository(db)
    audit_repo = AuditRepository(db)

    await user_repo.update_user(admin, {"hashed_password": password_hash})
    await user_repo.revoke_all_user_refresh_tokens(admin_id)
    await audit_repo.log_action(
        admin_id=admin_id,
        admin_email=admin_email,
        action="PASSWORD_RESET",
        entity_type="USER",
        entity_id=admin_id,
        details={
            "mechanism": input_mechanism,
            "scope": "hashed_password_only",
            "refresh_tokens_revoked": True,
        },
    )
    await db.commit()


def _consume_password_input() -> Tuple[str, str]:
    """
    Read the password either from temporary process env var ADMIN_RESET_PASSWORD
    (immediately removing it from os.environ) or via default hidden getpass prompt.
    """
    if ADMIN_RESET_PASSWORD_ENV in os.environ:
        env_password = os.environ.pop(ADMIN_RESET_PASSWORD_ENV, "")
        if not env_password or not env_password.strip():
            raise ValueError(
                f"{ADMIN_RESET_PASSWORD_ENV} was set in the environment but is empty."
            )
        return env_password, "backend_cli_env"

    new_password = getpass.getpass("Enter new admin password (hidden input): ")
    confirm_password = getpass.getpass("Confirm new admin password (hidden input): ")

    if not new_password:
        raise ValueError("Password cannot be empty.")
    if new_password != confirm_password:
        raise ValueError("Passwords do not match. Aborting without changes.")

    confirm_password = ""
    return new_password, "backend_cli_getpass"


async def _run_cli_reset() -> int:
    print(f"Target Admin Account: {TARGET_ADMIN_ID} ({TARGET_ADMIN_EMAIL})")
    print("Password policy: 8-128 chars with at least 1 uppercase, 1 lowercase, and 1 digit.")

    new_password = ""
    try:
        new_password, input_mechanism = _consume_password_input()
        validate_password_strength(new_password)

        async with AsyncSessionLocal() as session:
            await reset_admin_password_in_db(
                session,
                new_password,
                input_mechanism=input_mechanism,
            )

        print(
            f"Success: Password hash updated for {TARGET_ADMIN_ID} ({TARGET_ADMIN_EMAIL}) "
            f"via {input_mechanism}. Prior refresh tokens revoked and security audit log recorded."
        )
        return 0
    except KeyboardInterrupt:
        print("\nAborted by user. Database unchanged.", file=sys.stderr)
        return 130
    except (ValueError, LookupError, PermissionError, RuntimeError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Database reset failed ({type(exc).__name__}). No changes committed.", file=sys.stderr)
        return 1
    finally:
        os.environ.pop(ADMIN_RESET_PASSWORD_ENV, None)
        new_password = ""
        await engine.dispose()


def main() -> None:
    raise SystemExit(asyncio.run(_run_cli_reset()))


if __name__ == "__main__":
    main()
