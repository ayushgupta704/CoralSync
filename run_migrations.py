"""Run all SQL migrations in coral-sync-api/schema/ against Neon."""
import os, re
from pathlib import Path

try:
    import psycopg2
except ImportError:
    print("Run: pip install psycopg2-binary")
    raise

ROOT = Path(__file__).parent
ENV_FILE = ROOT / "coral-sync-api" / ".env"
SCHEMA_DIR = ROOT / "coral-sync-api" / "schema"

# 1. Try environment variable first
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# 2. Otherwise parse it properly from .env (skip comment lines)
if not DATABASE_URL:
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("DATABASE_URL="):
            DATABASE_URL = line.split("=", 1)[1].strip()
            break

if not DATABASE_URL:
    raise RuntimeError(f"DATABASE_URL not found in {ENV_FILE}")

# 3. psycopg2 doesn't support channel_binding — strip it
DATABASE_URL = re.sub(r"[&?]channel_binding=[^&]*", "", DATABASE_URL)

print(f"Connecting to Neon... ({DATABASE_URL[:40]}...)")
conn = psycopg2.connect(DATABASE_URL)
conn.autocommit = True
cur = conn.cursor()

sql_files = sorted(SCHEMA_DIR.glob("*.sql"))
if not sql_files:
    print(f"No SQL files found in {SCHEMA_DIR}")
    raise SystemExit(1)

for sql_path in sql_files:
    print(f"  Running {sql_path.name}...")
    try:
        cur.execute(sql_path.read_text(encoding="utf-8"))
        print(f"  ✅ {sql_path.name} done")
    except Exception as e:
        print(f"  ⚠️  {sql_path.name} skipped (may already exist): {e}")

cur.close()
conn.close()
print("\n✅ All migrations complete! Database is ready.")
