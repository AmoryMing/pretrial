"""SQLite 历史存储 -- 预审记录持久化"""

import aiosqlite
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "pretrial.db")


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS trials (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                product_desc TEXT NOT NULL,
                target_user TEXT NOT NULL,
                problem TEXT NOT NULL,
                roles_result TEXT,
                assumptions TEXT,
                checklist TEXT
            )
        """)
        await db.commit()


async def save_trial(product_desc: str, target_user: str, problem: str,
                     roles_result: list, assumptions: list, checklist: list) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "INSERT INTO trials (product_desc, target_user, problem, roles_result, assumptions, checklist) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (product_desc, target_user, problem,
             json.dumps(roles_result, ensure_ascii=False),
             json.dumps(assumptions, ensure_ascii=False),
             json.dumps(checklist, ensure_ascii=False))
        )
        await db.commit()
        return cursor.lastrowid


async def list_trials(limit: int = 20):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT id, created_at, product_desc, target_user, problem FROM trials "
            "ORDER BY id DESC LIMIT ?", (limit,)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_trial(trial_id: int):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM trials WHERE id = ?", (trial_id,)
        )
        row = await cursor.fetchone()
        if row is None:
            return None
        d = dict(row)
        d["roles_result"] = json.loads(d["roles_result"]) if d["roles_result"] else []
        d["assumptions"] = json.loads(d["assumptions"]) if d["assumptions"] else []
        d["checklist"] = json.loads(d["checklist"]) if d["checklist"] else []
        return d
