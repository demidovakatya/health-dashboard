# check_hrv.py
from db.connection import get_connection

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM hrv")
        count = cur.fetchone()[0]
        print(f"Записей в hrv: {count}")
        
        if count > 0:
            cur.execute("SELECT * FROM hrv LIMIT 3")
            for row in cur.fetchall():
                print(row)


# check_hrv_data.py
from db.connection import get_connection

with get_connection() as conn:
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM hrv")
        count = cur.fetchone()[0]
        print(f"Записей в hrv: {count}")
        
        if count > 0:
            cur.execute("SELECT date, weekly_avg, last_night_avg, status FROM hrv ORDER BY date DESC LIMIT 5")
            print("\nПоследние 5 записей HRV:")
            for row in cur.fetchall():
                print(f"  {row[0]}: недельный={row[1]}, прошлая ночь={row[2]}, статус={row[3]}")
        else:
            print("\n⚠️ НЕТ ДАННЫХ в hrv!")
            print("Запустите синхронизацию с Garmin:")
            print("  python sync.py --source garmin --days 30")
