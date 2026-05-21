# check_db_schema.py
import sys, os
sys.path.insert(0, os.path.dirname(__file__))

from db.connection import get_connection

def check_table_columns(table_name):
    """Проверяет колонки в таблице"""
    query = """
        SELECT column_name, data_type 
        FROM information_schema.columns 
        WHERE table_name = %s
        ORDER BY ordinal_position
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (table_name,))
            rows = cur.fetchall()
            
            if rows:
                print(f"\n📋 Таблица: {table_name}")
                print("-" * 40)
                for col_name, data_type in rows:
                    print(f"  {col_name}: {data_type}")
            else:
                print(f"\n❌ Таблица {table_name} не найдена")

if __name__ == "__main__":
    tables = ['daily_stats', 'running_stats', 'workouts', 'sleep', 'nutrition']
    
    for table in tables:
        check_table_columns(table)
