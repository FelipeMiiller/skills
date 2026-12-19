"""Quick smoke test for sql_helper.py edits. Run as: python tests_smoke.py"""
import sys
import os
import time

# Add scripts dir to path
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "scripts"))

from sql_helper import _validate_identifier, DatabaseHelper, uuid7, uuid7_timestamp_ms, uuid7_from_timestamp_ms

# --- Valid identifiers ---
for ok in ["users", "public.users", "user_id", "_t", "T1"]:
    assert _validate_identifier(ok, "test") == ok, ok
    print(f"  ok: {ok}")

# --- Invalid identifiers ---
for bad, why in [
    ("users; DROP TABLE x", "injection"),
    ("users--comment", "comment"),
    ("", "empty"),
    ("1users", "leading digit"),
    ("user name", "space"),
    ("public.users.evil", "too many dots"),
    ("public.`evil`", "backtick"),
]:
    try:
        _validate_identifier(bad, "test")
        print(f"  FAIL: {bad} was accepted")
        sys.exit(1)
    except ValueError as e:
        print(f"  rejected {bad!r} ({why}): ok")

# --- create_table_from_dict rejects injection ---
db = DatabaseHelper("sqlite:///:memory:")
try:
    db.create_table_from_dict("evil; DROP TABLE x", {"name": "Alice"})
    print("  FAIL: dangerous table_name accepted")
    sys.exit(1)
except ValueError:
    print("  create_table_from_dict rejects injection in table_name: ok")

# --- create_table_from_dict extended types ---
import decimal, datetime, uuid
sql = db.create_table_from_dict("users", {
    "name": "Alice",
    "age": 30,
    "active": True,
    "balance": decimal.Decimal("10.50"),
    "joined": datetime.date(2024, 1, 1),
    "external_id": uuid.UUID("12345678-1234-5678-1234-567812345678"),
})
print("  create_table_from_dict SQL:")
print(sql)
assert "DECIMAL" in sql, "Decimal not mapped"
assert "DATE" in sql, "date not mapped"
assert "UUID" in sql, "UUID not mapped"
print("  extended types mapped: ok")

# --- bulk_insert rejects inconsistent keys BEFORE touching DB ---
db_for_bulk = DatabaseHelper.__new__(DatabaseHelper)
db_for_bulk.dialect = "sqlite"
try:
    db_for_bulk.bulk_insert("users", [
        {"name": "Alice", "age": 30},
        {"name": "Bob"},  # missing age
    ])
    print("  FAIL: inconsistent records accepted")
    sys.exit(1)
except ValueError as e:
    print(f"  bulk_insert rejects inconsistent keys: ok ({e})")

# --- bulk_insert rejects SQL Server ---
db_for_bulk.dialect = "mssql"
try:
    db_for_bulk.bulk_insert("users", [{"name": "A"}])
    print("  FAIL: mssql bulk_insert did not raise")
    sys.exit(1)
except NotImplementedError:
    print("  bulk_insert rejects mssql: ok")

# --- bulk_insert rejects dangerous column key ---
db_for_bulk.dialect = "sqlite"
try:
    db_for_bulk.bulk_insert("users", [{"name; DROP TABLE users--": "Alice"}])
    print("  FAIL: dangerous column key accepted")
    sys.exit(1)
except ValueError:
    print("  bulk_insert rejects dangerous column key: ok")

# --- dialect detection (static method, no driver needed) ---
detect = DatabaseHelper._detect_dialect
assert detect("mssql+pyodbc://user:pw@host/db") == "mssql"
print("  dialect detection: mssql+pyodbc -> 'mssql' ok")

assert detect("sqlserver://user:pw@host/db") == "mssql"
print("  dialect detection: sqlserver:// -> 'mssql' ok")

assert detect("postgresql://user:pw@host/db") == "postgresql"
print("  dialect detection: postgresql -> 'postgresql' ok")

assert detect("postgres://user:pw@host/db") == "postgresql"
print("  dialect detection: postgres -> 'postgresql' ok")

assert detect("mysql+pymysql://user:pw@host/db") == "mysql"
print("  dialect detection: mysql+pymysql -> 'mysql' ok")

assert detect("sqlite:///path/to.db") == "sqlite"
print("  dialect detection: sqlite -> 'sqlite' ok")

try:
    detect("oracle://user:pw@host/db")
    print("  FAIL: oracle accepted")
    sys.exit(1)
except ValueError:
    print("  dialect detection: unknown -> ValueError ok")

# --- uuid7() basic shape ---
u = uuid7()
assert u.version == 7, f"version {u.version}"
assert u.variant is not None
print(f"  uuid7(): {u} (version={u.version})")

# --- uuid7_timestamp_ms roundtrip ---
ts_before = int(time.time() * 1000)
u = uuid7()
ts_extracted = uuid7_timestamp_ms(u)
ts_after = int(time.time() * 1000)
assert ts_before - 5 <= ts_extracted <= ts_after + 5, (ts_before, ts_extracted, ts_after)
print(f"  uuid7_timestamp_ms() roundtrip ok ({ts_extracted})")

# --- uuid7_timestamp_ms returns None for non-v7 UUIDs ---
import uuid as _uuid
v4 = _uuid.uuid4()
assert uuid7_timestamp_ms(v4) is None
print("  uuid7_timestamp_ms(): returns None for v4 ok")

# --- uuid7_from_timestamp_ms deterministic build ---
fixed_ts = 1_700_000_000_000   # 2023-11-14T22:13:20Z
fixed_rand = bytes(10)
u_from_ts = uuid7_from_timestamp_ms(fixed_ts, rand_bytes=fixed_rand)
assert u_from_ts.version == 7
assert uuid7_timestamp_ms(u_from_ts) == fixed_ts
print(f"  uuid7_from_timestamp_ms() deterministic ok")

# --- uuid7_from_timestamp_ms rejects out-of-range ---
try:
    uuid7_from_timestamp_ms(-1)
    print("  FAIL: negative ts_ms accepted")
    sys.exit(1)
except ValueError:
    print("  uuid7_from_timestamp_ms(): rejects negative ts_ms ok")

try:
    uuid7_from_timestamp_ms(1 << 50)
    print("  FAIL: huge ts_ms accepted")
    sys.exit(1)
except ValueError:
    print("  uuid7_from_timestamp_ms(): rejects 49-bit ts_ms ok")

# --- bulk of v7 UUIDs are time-ordered (the whole point of v7) ---
ids = [uuid7() for _ in range(50)]
assert ids == sorted(ids), "uuid7() output is not chronologically ordered"
print(f"  uuid7(): 50 sequential calls are time-ordered ok")

# --- DatabaseHelper.generate_uuid7() exposes the same helper ---
db = DatabaseHelper("sqlite:///:memory:")
sample = db.generate_uuid7()
assert isinstance(sample, str) and len(sample) == 36 and sample[14] == '7'
print(f"  DatabaseHelper.generate_uuid7() ok ({sample})")

print("\nALL OK")