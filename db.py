import json
import sqlite3

DB_PATH = "jobs.db"

def init_db():
    """初始化数据库，如果 jobs 表不存在就自动创建"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company TEXT NOT NULL,
                role TEXT NOT NULL,
                skills TEXT NOT NULL
            )
            """
        )
        conn.commit()

def save_job(company: str, role: str, skills: list[str]) -> int:
    """把提取出的岗位信息存入数据库，返回新记录的 id"""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute(
            "INSERT INTO jobs (company, role, skills) VALUES (?, ?, ?)",
            (company, role, json.dumps(skills, ensure_ascii=False)),
        )
        conn.commit()
        return cursor.lastrowid

def get_all_jobs() -> list[dict]:
    """查询所有已保存的岗位信息，按最新优先排序"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, company, role, skills FROM jobs ORDER BY id DESC"
        ).fetchall()
        return [
            {
                "id": row["id"],
                "company": row["company"],
                "role": row["role"],
                "skills": json.loads(row["skills"]),
            }
            for row in rows
        ]
def search_jobs_by_skill(skill: str) -> list[dict]:
    """根据技能关键词（不区分大小写）从数据库筛选岗位"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, company, role, skills FROM jobs WHERE LOWER(skills) LIKE ? ORDER BY id DESC",
            (f"%{skill.lower()}%",),
        ).fetchall()
        return [
            {
                "id": row["id"],
                "company": row["company"],
                "role": row["role"],
                "skills": json.loads(row["skills"]),
            }
            for row in rows
        ]
def get_job_by_id(job_id: int) -> dict | None:
    """根据岗位 ID 查询单条岗位信息，不存在则返回 None"""
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute(
            "SELECT id, company, role, skills FROM jobs WHERE id = ?",
            (job_id,),
        ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "company": row["company"],
            "role": row["role"],
            "skills": json.loads(row["skills"]),
        }
def delete_job(job_id: int) -> bool:
    """根据岗位 ID 删除记录，删除成功返回 True，不存在返回 False"""
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        conn.commit()
        return cursor.rowcount > 0