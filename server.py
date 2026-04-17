#!/usr/bin/env python3
"""
YouTube Transcript MCP Server

Exposes two tools to Claude Code (or any MCP client):
- fetch_youtube_transcript(url, languages, include_timestamps)
- list_youtube_transcripts(url)

Install:
    pip install mcp youtube-transcript-api

Register in Claude Code (~/.claude.json or via `claude mcp add`):
    claude mcp add youtube-transcript -- python /ABS/PATH/TO/server.py
"""
import re
from typing import Any
from urllib.parse import urlparse, parse_qs

from mcp.server.fastmcp import FastMCP
from youtube_transcript_api import (
    YouTubeTranscriptApi,
    TranscriptsDisabled,
    NoTranscriptFound,
    VideoUnavailable,
)

mcp = FastMCP("youtube-transcript")


def extract_video_id(url_or_id: str) -> str:
    """Extract YouTube video ID from a URL, or return as-is if already an ID."""
    url_or_id = url_or_id.strip()

    # already an 11-char video ID
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url_or_id):
        return url_or_id

    parsed = urlparse(url_or_id)
    host = (parsed.hostname or "").lower()

    if host == "youtu.be":
        vid = parsed.path.lstrip("/").split("/")[0]
        if vid:
            return vid

    if host in {"www.youtube.com", "youtube.com", "m.youtube.com", "music.youtube.com"}:
        if parsed.path == "/watch":
            v = parse_qs(parsed.query).get("v", [])
            if v:
                return v[0]
        parts = parsed.path.strip("/").split("/")
        if len(parts) >= 2 and parts[0] in {"shorts", "embed", "live", "v"}:
            return parts[1]

    raise ValueError(f"Cannot extract YouTube video ID from: {url_or_id!r}")


def _pick_transcript(transcript_list, languages: list[str]):
    """Prefer manual > generated in the requested language order, fall back to translation."""
    try:
        return transcript_list.find_manually_created_transcript(languages)
    except NoTranscriptFound:
        pass
    try:
        return transcript_list.find_generated_transcript(languages)
    except NoTranscriptFound:
        pass
    # last resort: first available, translated if possible
    available = list(transcript_list)
    if not available:
        raise NoTranscriptFound("No transcripts at all", languages, None)
    t = available[0]
    if languages and t.is_translatable:
        try:
            return t.translate(languages[0])
        except Exception:
            pass
    return t


@mcp.tool()
def fetch_youtube_transcript(
    url: str,
    languages: list[str] = ["ko", "en"],
    include_timestamps: bool = False,
) -> dict[str, Any]:
    """
    Fetch the transcript of a YouTube video.

    Args:
        url: YouTube URL or 11-char video ID. Supports watch, shorts, youtu.be, embed, live.
        languages: language codes in priority order (e.g. ['ko', 'en']).
                   Manual captions are preferred over auto-generated.
        include_timestamps: if True, return per-segment start/duration; else joined text.

    Returns:
        dict with keys: video_id, language, is_generated, text OR segments.
        On failure: dict with "error".
    """
    try:
        video_id = extract_video_id(url)
    except ValueError as e:
        return {"error": str(e)}

    try:
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        transcript = _pick_transcript(transcript_list, languages)
        fetched = transcript.fetch()

        segments = [
            {"text": s.text, "start": s.start, "duration": s.duration}
            for s in fetched
        ]

        result: dict[str, Any] = {
            "video_id": video_id,
            "language": transcript.language_code,
            "is_generated": transcript.is_generated,
        }
        if include_timestamps:
            result["segments"] = segments
        else:
            result["text"] = " ".join(s["text"] for s in segments)
        return result

    except TranscriptsDisabled:
        return {"error": "Transcripts disabled for this video", "video_id": video_id}
    except VideoUnavailable:
        return {"error": "Video unavailable", "video_id": video_id}
    except NoTranscriptFound as e:
        return {"error": f"No transcript found: {e}", "video_id": video_id}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "video_id": video_id}


@mcp.tool()
def list_youtube_transcripts(url: str) -> dict[str, Any]:
    """
    List all available transcript tracks for a YouTube video.
    Useful before calling fetch_youtube_transcript to pick a language.
    """
    try:
        video_id = extract_video_id(url)
    except ValueError as e:
        return {"error": str(e)}

    try:
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        tracks = [
            {
                "language": t.language,
                "language_code": t.language_code,
                "is_generated": t.is_generated,
                "is_translatable": t.is_translatable,
            }
            for t in transcript_list
        ]
        return {"video_id": video_id, "tracks": tracks}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}", "video_id": video_id}


if __name__ == "__main__":
    mcp.run()
