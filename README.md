# youtube-transcript-mcp

A minimal MCP (Model Context Protocol) server that fetches YouTube video transcripts.
Built to plug into Claude Code (or any MCP client) so you can say
"summarize this video: <url>" and have the assistant pull the transcript automatically.

## Tools exposed

| Tool | Description |
|------|-------------|
| `fetch_youtube_transcript(url, languages=["ko","en"], include_timestamps=False)` | Fetch transcript. Prefers manual > auto-generated > translated. |
| `list_youtube_transcripts(url)` | List all available transcript tracks for a video. |

Supports: `watch?v=`, `youtu.be/`, `/shorts/`, `/embed/`, `/live/`, `m.youtube.com`, `music.youtube.com`, and bare 11-char video IDs.

## Install

Requires Python 3.10+.

```bash
git clone https://github.com/<you>/youtube-transcript-mcp.git
cd youtube-transcript-mcp
python3 -m pip install -r requirements.txt
```

## Quick test (without MCP)

```bash
python3 -c "
from server import fetch_youtube_transcript
r = fetch_youtube_transcript('https://youtu.be/jNQXAC9IVRw', languages=['en'])
print(r.get('text', r.get('error'))[:300])
"
```

Expected output: `All right, so here we are in front of the elephants...`

## Register with Claude Code

```bash
claude mcp add youtube-transcript -- python3 $(pwd)/server.py
claude mcp list   # verify
```

Then in any Claude Code session: "이 영상 요약해줘: https://youtu.be/..."

## End-to-end MCP test

```bash
python3 test_client.py
```

Spawns the server over stdio, lists tools, calls both tools, prints results.

## Known limitations

- `youtube-transcript-api` is occasionally rate-limited by cloud IPs (AWS/GCP/OCI).
  Usually fine from residential/home IPs.
- Fails on videos where the creator has disabled captions entirely.
  Future fallback options: `yt-dlp` subtitle extraction, Whisper transcription, Gemini multimodal.

## License

MIT
