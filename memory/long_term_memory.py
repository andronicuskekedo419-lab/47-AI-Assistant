
import sqlite3
from pathlib import Path
from datetime import datetime


class LongTermMemory:
    def __init__(self, database_path=None):
        project_root = Path(__file__).resolve().parent.parent

        self.database_path = (
            Path(database_path)
            if database_path
            else project_root / "data" / "47_memory.db"
        )

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._create_database()

    def _connect(self):
        return sqlite3.connect(self.database_path)

    def _create_database(self):
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    category TEXT NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
            """)
            connection.commit()

    @staticmethod
    def _normalise(text):
        return " ".join(text.lower().strip().split())

    def remember(self, content, category="general"):
        content = content.strip()
        category = category.strip().lower()

        if not content:
            return False

        now = datetime.now().isoformat(timespec="seconds")
        normalised_content = self._normalise(content)

        try:
            with self._connect() as connection:
                existing = connection.execute("""
                    SELECT id, content
                    FROM memories
                    WHERE category = ?
                """, (category,)).fetchall()

                for memory_id, existing_content in existing:
                    if self._normalise(existing_content) == normalised_content:
                        return True

                connection.execute("""
                    INSERT INTO memories (
                        category,
                        content,
                        created_at,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?)
                """, (category, content, now, now))

                connection.commit()

            return True

        except sqlite3.Error as error:
            print(f"47 Memory Error: {error}")
            return False

    def update(self, memory_id, new_content, category=None):
        new_content = new_content.strip()

        if not new_content:
            return False

        now = datetime.now().isoformat(timespec="seconds")

        try:
            with self._connect() as connection:
                if category:
                    cursor = connection.execute("""
                        UPDATE memories
                        SET content = ?,
                            category = ?,
                            updated_at = ?
                        WHERE id = ?
                    """, (
                        new_content,
                        category.strip().lower(),
                        now,
                        memory_id
                    ))
                else:
                    cursor = connection.execute("""
                        UPDATE memories
                        SET content = ?,
                            updated_at = ?
                        WHERE id = ?
                    """, (
                        new_content,
                        now,
                        memory_id
                    ))

                connection.commit()
                return cursor.rowcount > 0

        except sqlite3.Error as error:
            print(f"47 Memory Error: {error}")
            return False

    def recall(self, query=None, category=None, limit=20):
        sql = """
            SELECT id, category, content, created_at, updated_at
            FROM memories
            WHERE 1 = 1
        """

        parameters = []

        if query:
            sql += " AND content LIKE ?"
            parameters.append(f"%{query.strip()}%")

        if category:
            sql += " AND category = ?"
            parameters.append(category.strip().lower())

        sql += " ORDER BY id DESC LIMIT ?"
        parameters.append(limit)

        try:
            with self._connect() as connection:
                connection.row_factory = sqlite3.Row

                rows = connection.execute(
                    sql,
                    parameters
                ).fetchall()

                return [dict(row) for row in rows]

        except sqlite3.Error as error:
            print(f"47 Memory Error: {error}")
            return []

    def forget(self, memory_id):
        try:
            with self._connect() as connection:
                cursor = connection.execute(
                    "DELETE FROM memories WHERE id = ?",
                    (memory_id,)
                )

                connection.commit()
                return cursor.rowcount > 0

        except sqlite3.Error as error:
            print(f"47 Memory Error: {error}")
            return False

    def clear_all(self):
        try:
            with self._connect() as connection:
                connection.execute("DELETE FROM memories")
                connection.commit()

            return True

        except sqlite3.Error as error:
            print(f"47 Memory Error: {error}")
            return False

    def count(self):
        try:
            with self._connect() as connection:
                result = connection.execute(
                    "SELECT COUNT(*) FROM memories"
                ).fetchone()

                return result[0]

        except sqlite3.Error as error:
            print(f"47 Memory Error: {error}")
            return 0
