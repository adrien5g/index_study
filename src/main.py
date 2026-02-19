from database import Database
from datetime import datetime

if __name__ == "__main__":
    db = Database(enable_index=True)

    column, value = "name", "Davi Lucca da Cunha"
    print(f"Query: {column} = '{value}'")

    start_time = datetime.now()
    data = db.select(column=column, value=value)
    elapsed = datetime.now() - start_time

    print(f"Records found : {len(data)}")
    print(f"Time elapsed  : {elapsed.total_seconds():.4f}s")
    print(f"Index used    : {db.enable_index}")
