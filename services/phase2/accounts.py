"""Local accounts. Callers obtain identity exclusively from server session state."""

import json
import secrets
from collections import defaultdict
from threading import Lock
from time import monotonic

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from email_validator import validate_email
from sqlalchemy import text

import database

HASH = PasswordHasher()
DUMMY = HASH.hash(secrets.token_urlsafe(32))
attempts = defaultdict(list)
lock = Lock()


def email(value):
    return validate_email(value.strip(), check_deliverability=False).normalized.lower()


def password(value):
    if (
        not 12 <= len(value) <= 128
        or sum(
            any(test(c) for c in value)
            for test in (
                str.islower,
                str.isupper,
                str.isdigit,
                lambda c: not c.isalnum(),
            )
        )
        < 3
    ):
        raise ValueError("Password strength")
    return HASH.hash(value)


def verified(digest, value):
    try:
        return len(value) <= 128 and HASH.verify(digest, value)
    except (VerificationError, InvalidHashError):
        return False


def throttle(key):
    now = monotonic()
    with lock:
        for k in list(attempts):
            attempts[k] = [t for t in attempts[k] if now - t < 300]
            if not attempts[k]:
                del attempts[k]
        if len(attempts) >= 200 or len(attempts[key]) >= 5:
            raise PermissionError()
        attempts[key].append(now)


def _write(sql, args):
    with database.get_engine().begin() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ WRITE")
        if conn.execute(text(sql), args).rowcount != 1:
            raise PermissionError()


def register(address, name, value):
    address = email(address)
    throttle("register:" + address)
    _write(
        """insert into public.users(email,display_name,password_hash,account_status)
    values(:email,:name,:digest,'active')""",
        dict(email=address, name=name.strip()[:80] or None, digest=password(value)),
    )


def login(address, value):
    address = email(address)
    throttle(address)
    rows = database.query(
        "select user_id,password_hash,updated_at from public.users where email=:email and account_status='active'",
        dict(email=address),
    )
    if not verified(rows[0]["password_hash"] if rows else DUMMY, value) or not rows:
        raise PermissionError()
    return rows[0]["user_id"], rows[0]["updated_at"]


def establish(state, identity=None):
    state.clear()
    if identity:
        state["_identity"] = (*identity, monotonic())


def current(state):
    if "_identity" not in state:
        return None
    uid, version, last = state["_identity"]
    if monotonic() - last < 1800:
        rows = database.query(
            """select user_id,email,display_name,account_role,created_at from public.users
        where user_id=:uid and account_status='active' and updated_at=:version""",
            dict(uid=uid, version=version),
        )
        if rows:
            state["_identity"] = (uid, version, monotonic())
            return dict(rows[0])
    establish(state)
    return None


def change(user, old, new):
    uid, stamp = login(user["email"], old)
    if uid != user["user_id"] or old == new:
        raise PermissionError()
    _write(
        """update public.users set password_hash=:digest,updated_at=now()
    where user_id=:uid and updated_at=:stamp and account_status='active'""",
        dict(uid=uid, stamp=stamp, digest=password(new)),
    )


def owner(user):
    if not user or not user.get("user_id"):
        raise PermissionError()
    return user["user_id"]


def history(user, insights=False):
    sql = (
        "select generated_at,insight_type,model_name,summary,filter_scope from public.ai_insights"
        if insights
        else "select occurred_at,activity_type,page_scope from public.analysis_history"
    )
    return [
        dict(r)
        for r in database.query(
            sql + " where user_id=:uid order by 1 desc limit 50", dict(uid=owner(user))
        )
    ]


def record(user, page, action):
    _write(
        """insert into public.analysis_history(user_id,page_scope,activity_type)
    select user_id,:page,:action from public.users where user_id=:uid and account_status='active'""",
        dict(uid=owner(user), page=page, action=action),
    )


def save(user, result):
    _write(
        """insert into public.ai_insights(user_id,insight_type,summary,filter_scope,model_name)
    select user_id,:kind,:body,cast(:scope as jsonb),:model from public.users where user_id=:uid and account_status='active'""",
        dict(
            uid=owner(user),
            kind=result["kind"],
            body=json.dumps(result, ensure_ascii=False),
            scope=json.dumps(result["scope"]),
            model=result["model"],
        ),
    )
