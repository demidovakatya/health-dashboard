# check_daily_stats_columns.py
from db.connection import get_connection

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'daily_stats'
            ORDER BY ordinal_position
        """)
        print("Колонки в daily_stats:")
        for col in cur.fetchall():
            print(f"  - {col[0]}: {col[1]}")
