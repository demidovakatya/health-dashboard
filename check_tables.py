# check_tables.py
from db.connection import get_connection

with get_connection() as conn:
    with conn.cursor() as cur:
        # Проверяем все таблицы
        cur.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name
        """)
        tables = cur.fetchall()
        print("Существующие таблицы:")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Проверяем конкретно hrv
        cur.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = 'hrv'
            )
        """)
        exists = cur.fetchone()[0]
        print(f"\nТаблица hrv существует: {exists}")
