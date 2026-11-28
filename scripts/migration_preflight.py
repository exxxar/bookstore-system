#!/usr/bin/env python3
"""Apply all Alembic revisions against a disposable SQLite database and verify delivery schema."""
from pathlib import Path
import os, sqlite3, subprocess, tempfile
root=Path(__file__).resolve().parents[1]
backend=root/'backend'
with tempfile.TemporaryDirectory(prefix='bookstore-migration-check-') as td:
    db=Path(td)/'test.sqlite3'
    env=os.environ.copy();env['DATABASE_URL']=f'sqlite:///{db.as_posix()}'
    result=subprocess.run(['alembic','upgrade','head'],cwd=backend,env=env,capture_output=True,text=True)
    if result.returncode:
        print(result.stdout);print(result.stderr);raise SystemExit(result.returncode)
    con=sqlite3.connect(db)
    tables={r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    required={'saved_addresses','pickup_points','orders','alembic_version','delivery_assignments','delivery_events','user_notifications','push_devices'}
    missing=required-tables
    if missing:raise SystemExit(f'Missing tables after migration: {sorted(missing)}')
    cols={r[1] for r in con.execute('PRAGMA table_info(orders)')}
    if not {'pickup_point_id','delivery_confirmation_code'} <= cols:raise SystemExit('orders courier delivery columns missing')
    assignment_cols={r[1] for r in con.execute('PRAGMA table_info(delivery_assignments)')}
    if not {'order_id','courier_id','status','assigned_by_id','delivered_at','route_sequence','route_batch_id'} <= assignment_cols:raise SystemExit('delivery_assignments schema incomplete')
    event_cols={r[1] for r in con.execute('PRAGMA table_info(delivery_events)')}
    if not {'assignment_id','actor_id','event_type','created_at'} <= event_cols:raise SystemExit('delivery_events schema incomplete')
    address_cols={r[1] for r in con.execute('PRAGMA table_info(saved_addresses)')}
    if not {'user_id','latitude','longitude','address'} <= address_cols:raise SystemExit('saved_addresses schema incomplete')
    loc_cols={r[1] for r in con.execute('PRAGMA table_info(courier_locations)')}
    if not {'assignment_id','courier_id','latitude','longitude','recorded_at'} <= loc_cols:raise SystemExit('courier_locations schema incomplete')
    con.close()
print('Migration preflight passed: fresh SQLite upgraded to head; delivery logistics, GPS, notifications, push-device tables and courier optimization dependencies exist.')
