import asyncio, json, os, sys, tempfile
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

DB = os.path.join(tempfile.mkdtemp(), "mem.json")
def params(): return StdioServerParameters(command=sys.executable, args=["server.py"], env={**os.environ, "TM_MEMORY_PATH": DB})
async def call(s, tool, **kw):
    r = await s.call_tool(tool, kw)
    return r.structuredContent if getattr(r, "structuredContent", None) else json.loads(r.content[0].text)

async def session1():
    async with stdio_client(params()) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [t.name for t in (await s.list_tools()).tools]; print("tools:", len(tools), tools)
            print("\n[1] 決定→撤回(消さない)")
            await call(s, "tm_invent", name="DB=SQLite", value="開発用に決定", subject="agent_a")
            print(" 撤回:", (await call(s, "tm_recede", name="DB=SQLite", note="本番に不向きと判明", subject="agent_a"))["phase"])
            print(" 撤回済みに再度撤回:", (await call(s, "tm_recede", name="DB=SQLite", subject="agent_a")).get("illegal_operation"))
            print(" 再開(↺は別個体):", (await call(s, "tm_echo", name="DB=SQLite", new_name="DB=SQLite(WAL)", value="WAL設定で再検討", subject="agent_a"))["phase"])

            print("\n[2] 食い違う報告(決めない→証拠で決着→却下も残る)")
            await call(s, "tm_report", name="テストは通っているか", source="runner_log", phase="●", confidence=0.80, subject="agent_a")
            await call(s, "tm_report", name="テストは通っているか", source="reviewer_comment", phase="○", confidence=0.70, subject="agent_a")
            r1 = await call(s, "tm_resolve", name="テストは通っているか", subject="agent_a"); print(" 拮抗:", r1["resolved"])
            await call(s, "tm_report", name="テストは通っているか", source="ci_full_run", phase="●", confidence=0.95, subject="agent_a")
            r2 = await call(s, "tm_resolve", name="テストは通っているか", subject="agent_a"); print(" 証拠追加後:", r2["resolved"], r2["phase"])
            h = await call(s, "tm_history", name="テストは通っているか", subject="agent_a")
            for x in h["history"]: print("   -", x["op"], x["note"][:90])

            print("\n[3] 硬い不在 vs 軟い不在")
            await call(s, "tm_invent", name="api_key", subject="agent_a"); await call(s, "tm_seal", name="api_key", hard=True, reason="キーが失効", subject="agent_a")
            print(" 硬い不在の解除:", (await call(s, "tm_unseal", name="api_key", subject="agent_a")).get("illegal_operation", "")[:60])
            await call(s, "tm_invent", name="rate_limited_api", subject="agent_a"); await call(s, "tm_seal", name="rate_limited_api", hard=False, reason="429", subject="agent_a")
            print(" 軟い不在の解除:", (await call(s, "tm_unseal", name="rate_limited_api", subject="agent_a"))["ok"])

            print("\n[4] 2つのAI(観測者)で、同じものを別々に持つ")
            await call(s, "tm_invent", name="リリース可否", value="可", subject="agent_a")
            await call(s, "tm_invent", name="リリース可否", value="不可(セキュリティ未確認)", subject="agent_b")
            d = await call(s, "tm_diff", name="リリース可否", subjects=["agent_a", "agent_b", "agent_c"])
            for k, v in d["by_subject"].items(): print("  ", k, v.get("phase", ""), v.get("value", v.get("state")))

async def session2():
    print("\n[5] サーバーを再起動しても残っている(別プロセス)")
    async with stdio_client(params()) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            q = await call(s, "tm_query", subject="agent_a")
            print(" 件数:", len(q["entities"]), "/ 撤回済み(○):", [e["name"] for e in q["entities"] if e["phase"] == "○"])
            print(" 未解決:", (await call(s, "tm_query", subject="agent_a", unresolved_only=True))["unresolved"])

async def main(): await session1(); await session2()
asyncio.run(main())
