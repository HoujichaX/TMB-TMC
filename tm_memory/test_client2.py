import asyncio, json, os, sys, tempfile
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

DB = os.path.join(tempfile.mkdtemp(), "mem.json")
def params(): return StdioServerParameters(command=sys.executable, args=["server.py"], env={**os.environ, "TM_MEMORY_PATH": DB})
async def call(s, tool, **kw):
    r = await s.call_tool(tool, kw)
    return r.structuredContent if getattr(r, "structuredContent", None) else json.loads(r.content[0].text)

async def main():
    async with stdio_client(params()) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            names = [t.name for t in (await s.list_tools()).tools]
            print("tools:", len(names)); assert "tm_cap_reinforcement" in names and "tm_flag_risk" in names and "tm_materialize_risk" in names

            print("\n[飽和] エージェントが自分の過去の結論を5回参照")
            await call(s, "tm_invent", name="このライブラリは安全", subject="agent_a")
            await call(s, "tm_cap_reinforcement", name="このライブラリは安全", cap=2, subject="agent_a")
            for i in range(5):
                await call(s, "tm_observe", name="このライブラリは安全", reading=f"{i}回目の自己参照", subject="agent_a")
            v = await call(s, "tm_query", subject="agent_a", name_contains="安全")
            e = v["entities"][0]
            print(" reinforcement:", e["reinforcement"], "cap:", e["reinforcement_cap"], "reading:", e["reading"])

            print("\n[外生リスク] 依存ライブラリの廃止予定を先に登録→実際に起きた")
            await call(s, "tm_flag_risk", name="lodash_deprecation", p=0.4, note="メンテナがアーカイブを示唆", subject="agent_a")
            try:
                await call(s, "tm_flag_risk", name="x", p=1.0, subject="agent_a")
            except Exception as ex:
                print(" p=1を弾く(クライアント側で例外):", str(ex)[:80])
            m = await call(s, "tm_materialize_risk", name="lodash_deprecation", note="正式にdeprecated扱いに", subject="agent_a")
            print(" 実現後:", m["phase"], "risk_p:", m["risk_p"])
            h = await call(s, "tm_history", name="lodash_deprecation", subject="agent_a")
            for x in h["history"]: print("  -", x["op"], x["note"][:60])
asyncio.run(main())
