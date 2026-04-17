"""Spawn server.py via stdio and exercise both tools as a real MCP client."""
import asyncio
import json
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    params = StdioServerParameters(command="python3", args=["server.py"])
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("=== tools advertised ===")
            for t in tools.tools:
                print(f"  - {t.name}")
            print()

            # Case 1: bad URL → should get clean error, not crash
            print("=== call with invalid URL ===")
            r = await session.call_tool("fetch_youtube_transcript",
                                        {"url": "https://vimeo.com/12345"})
            print(r.content[0].text)
            print()

            # Case 2: real YouTube URL → will hit network; expect network error,
            # but proves the full MCP plumbing + URL parsing + API call path
            print("=== call with real YouTube URL (network will fail in sandbox) ===")
            r = await session.call_tool("fetch_youtube_transcript",
                                        {"url": "https://youtu.be/jNQXAC9IVRw",
                                         "languages": ["en"]})
            payload = json.loads(r.content[0].text)
            print(f"  video_id parsed: {payload.get('video_id')}")
            print(f"  error: {payload.get('error', '(none)')[:120]}")
            print()

            print("=== list_youtube_transcripts ===")
            r = await session.call_tool("list_youtube_transcripts",
                                        {"url": "jNQXAC9IVRw"})
            payload = json.loads(r.content[0].text)
            print(f"  video_id parsed: {payload.get('video_id')}")
            print(f"  error: {payload.get('error', '(none)')[:120]}")


asyncio.run(main())
