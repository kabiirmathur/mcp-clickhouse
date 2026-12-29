# What an MCP client gets from this server.
import asyncio, json, os, time
from fastmcp import Client
from mcp_clickhouse.mcp_server import mcp
async def main():
    async with Client(mcp) as c:
        async def call(tool, **a):
            r = await c.call_tool(tool, a, raise_on_error=False)
            return r.content[0].text
        print(os.environ["CLICKHOUSE_USER"])
        print("  list_databases ->", await call("list_databases"))
        out = await call("list_tables", database="lake")
        try:
            d = json.loads(out)
            print("  list_tables(lake) ->", d["total_tables"], [(t["name"], t["engine"], [(x["name"], x["column_type"]) for x in t["columns"]]) for t in d["tables"]])
        except Exception: print("  list_tables(lake) ->", out[:600])
        t = time.time(); d = json.loads(await call("list_tables", database="default"))
        print("  list_tables(default) ->", [t["name"] for t in d["tables"]], f"in {time.time() - t:.1f}s")
        print("  run_query ->", (await call("run_query", query="SELECT count() FROM lake.`shop.orders`"))[:300])
asyncio.run(main())
