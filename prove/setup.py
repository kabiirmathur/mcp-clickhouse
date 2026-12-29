# A real Iceberg table in a real REST catalog, and a ClickHouse database that points at the catalog.
import time, boto3, clickhouse_connect, pyarrow as pa
from pyiceberg.catalog import load_catalog
s3 = boto3.client("s3", endpoint_url="http://localhost:9002", aws_access_key_id="admin", aws_secret_access_key="password", region_name="us-east-1")
for _ in range(60):
    try: s3.create_bucket(Bucket="lakehouse"); break
    except Exception as e: err = e; time.sleep(1)
else: raise err
cat = None
for _ in range(60):
    try:
        cat = load_catalog("rest", uri="http://localhost:8181", **{"s3.endpoint": "http://localhost:9002", "s3.access-key-id": "admin", "s3.secret-access-key": "password", "s3.region": "us-east-1"}); break
    except Exception as e: err = e; time.sleep(1)
else: raise err
cat.create_namespace("shop")
rows = pa.table({"id": [1, 2, 3], "item": ["a", "b", "c"]})
for name in ("orders", "refunds"): cat.create_table(f"shop.{name}", schema=rows.schema).append(rows)
for _ in range(60):
    try: c = clickhouse_connect.get_client(host="localhost", username="default", password="clickhouse"); break
    except Exception as e: err = e; time.sleep(1)
else: raise err
print("ClickHouse", c.server_version)
print("settings ->", c.query("SELECT name, value, default, readonly FROM system.settings WHERE name ILIKE '%in_system_tables%'").result_rows)
c.command("CREATE DATABASE lake ENGINE = DataLakeCatalog('http://rest:8181/v1', 'admin', 'password') SETTINGS catalog_type = 'rest', storage_endpoint = 'http://minio:9000/lakehouse', warehouse = 'lakehouse'", settings={"allow_experimental_database_iceberg": 1})
c.command("CREATE USER reader IDENTIFIED BY 'reader' SETTINGS readonly = 1")
c.command("GRANT SELECT, SHOW ON *.* TO reader")
if c.query("SELECT count() FROM system.settings WHERE name = 'show_data_lake_catalogs_in_system_tables'").result_rows[0][0]:
    c.command("CREATE USER reader_on IDENTIFIED BY 'reader' SETTINGS readonly = 1, show_data_lake_catalogs_in_system_tables = 1")
    c.command("GRANT SELECT, SHOW ON *.* TO reader_on")
c.command("CREATE TABLE default.plain (id Int64) ENGINE = MergeTree ORDER BY id")
for _ in range(10):
    try: print("SHOW TABLES FROM lake ->", c.query("SHOW TABLES FROM lake").result_rows); break
    except Exception as e: err = e; time.sleep(2)
else: raise err
