import pymysql

LOCAL = dict(host="127.0.0.1", port=3307, user="root", password="root123", database="campus_rag", charset="utf8mb4")
REMOTE = dict(
    host="tramway.proxy.rlwy.net", port=58888, user="root",
    password="OTPeQBnXkymmMFyIwhIBjwDaAKZGIwUN", database="railway", charset="utf8mb4"
)

TABLES = ["users", "documents", "document_chunks", "qa_logs", "analytics_results"]
BATCH = 100

def main():
    src = pymysql.connect(**LOCAL, cursorclass=pymysql.cursors.DictCursor)
    dst = pymysql.connect(**REMOTE, cursorclass=pymysql.cursors.DictCursor)
    sc = src.cursor()
    dc = dst.cursor()

    dc.execute("SET FOREIGN_KEY_CHECKS=0")
    for t in ["document_chunks", "documents", "qa_logs", "analytics_results", "users"]:
        dc.execute(f"TRUNCATE TABLE {t}")
    dc.execute("SET FOREIGN_KEY_CHECKS=1")
    dst.commit()

    for t in TABLES:
        sc.execute(f"SELECT * FROM {t}")
        rows = sc.fetchall()
        if not rows:
            print(f"[{t}] 0 rows")
            continue

        cols = list(rows[0].keys())
        placeholders = ",".join(["%s"] * len(cols))
        col_str = ",".join(f"`{c}`" for c in cols)
        sql = f"INSERT INTO {t} ({col_str}) VALUES ({placeholders})"

        total = 0
        for i in range(0, len(rows), BATCH):
            chunk = rows[i:i + BATCH]
            values = [tuple(r[c] for c in cols) for r in chunk]
            dc.executemany(sql, values)
            dst.commit()
            total += len(chunk)
            print(f"[{t}] 已写入 {total}/{len(rows)}")
        print(f"[{t}] 完成，共 {len(rows)} 条")

    sc.close(); dc.close(); src.close(); dst.close()
    print("全部迁移完成")

if __name__ == "__main__":
    main()