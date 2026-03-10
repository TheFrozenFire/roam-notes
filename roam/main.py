"""Roam (ro.am) transcript downloader using the official REST API.

Usage:
    cd roam && uv run main.py              # Download all new transcripts
    cd roam && uv run main.py --discover   # List meetings without downloading
"""

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

import requests
from dotenv import load_dotenv

# Load .env from project root first, then roam/.env for overrides
_PROJECT_ROOT = Path(__file__).parent.parent
_ENV_PATH = Path(__file__).parent / ".env"
load_dotenv(_PROJECT_ROOT / ".env")
load_dotenv(_ENV_PATH, override=True)

API_BASE = "https://api.ro.am"
OUTPUT_DIR = Path(__file__).parent / "transcripts"

ROAM_TOKEN = os.environ.get("ROAM_TOKEN", "")

if not ROAM_TOKEN:
    print("Error: ROAM_TOKEN must be set in .env")
    print("Get an API token from https://developer.ro.am")
    sys.exit(1)

HEADERS = {
    "Authorization": f"Bearer {ROAM_TOKEN}",
    "Content-Type": "application/json",
}


def api_get(path: str, params: dict | None = None) -> dict:
    url = f"{API_BASE}{path}"
    if params:
        url += f"?{urlencode(params)}"
    resp = requests.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json()


def ms_to_vtt_timestamp(ms: int) -> str:
    """Convert milliseconds to VTT timestamp HH:MM:SS.mmm"""
    hours, remainder = divmod(ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}.{millis:03d}"


def cues_to_vtt(cues: list[dict], metadata: dict | None = None) -> str:
    lines = ["WEBVTT", ""]
    if metadata:
        lines.append("NOTE metadata")
        lines.append(json.dumps(metadata))
        lines.append("")
    for i, cue in enumerate(cues, 1):
        start = ms_to_vtt_timestamp(cue["startOffset"])
        end = ms_to_vtt_timestamp(cue["endOffset"])
        speaker = cue.get("speaker", "Unknown")
        text = cue.get("text", "")
        lines.append(str(i))
        lines.append(f"{start} --> {end}")
        lines.append(f"<v {speaker}>{text}")
        lines.append("")
    return "\n".join(lines)


def list_all_transcripts() -> list[dict]:
    """Paginate through all transcripts via the REST API."""
    all_transcripts = []
    cursor = None
    page = 0

    while True:
        page += 1
        print(f"  Fetching transcript page {page}...")
        params = {"limit": 100}
        if cursor:
            params["cursor"] = cursor

        result = api_get("/v0/transcript.list", params)
        transcripts = result.get("transcripts", [])

        if not transcripts:
            break

        all_transcripts.extend(transcripts)
        print(f"  Got {len(transcripts)} entries (total: {len(all_transcripts)})")

        cursor = result.get("nextCursor")
        if not cursor or len(transcripts) < 100:
            break

        time.sleep(0.3)

    return all_transcripts


def get_transcript(transcript_id: str) -> dict | None:
    """Fetch full transcript with cues, summary, and action items."""
    try:
        return api_get("/v0/transcript.info", {"id": transcript_id})
    except requests.HTTPError as e:
        print(f"  Error fetching transcript: {e}")
        return None


def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Phase 1: list all transcripts
    print("Fetching all transcripts...")
    transcripts = list_all_transcripts()
    print(f"\nTotal transcripts discovered: {len(transcripts)}\n")

    if not transcripts:
        print("No transcripts found.")
        return

    if "--discover" in sys.argv:
        for i, t in enumerate(transcripts):
            transcript_id = t.get("id", "?")
            start = t.get("start", "")
            date_str = start[:10] if start else "unknown"
            participants = [p.get("name", "?") for p in t.get("participants", [])]
            print(f"  [{i+1}] {date_str} - {', '.join(participants)} ({transcript_id})")
        return

    # Phase 2: fetch full transcripts and save as VTT
    new_count = 0
    for i, entry in enumerate(transcripts):
        transcript_id = entry["id"]
        meeting_id = entry.get("meetingId", transcript_id)
        start_str = entry.get("start", "")
        end_str = entry.get("end", "")
        participants = [p.get("name", "?") for p in entry.get("participants", [])]

        start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00")) if start_str else None
        date_str = start_dt.strftime("%Y-%m-%d") if start_dt else "unknown"

        # Use meetingId as filename for compatibility with existing transcripts
        # that were saved by the WebSocket-based script
        filename = f"{meeting_id}.vtt"
        filepath = OUTPUT_DIR / filename

        # Also check if saved under transcript ID
        alt_filepath = OUTPUT_DIR / f"{transcript_id}.vtt"

        if filepath.exists() or alt_filepath.exists():
            continue

        print(f"[{i+1}/{len(transcripts)}] {date_str} - {', '.join(participants)}")

        full = get_transcript(transcript_id)
        if not full:
            print(f"  No transcript content available.")
            print()
            continue

        cues = full.get("cues", [])
        if len(cues) < 5:
            print(f"  Skipping - only {len(cues)} cues (too short).")
            print()
            continue

        event_name = full.get("eventName", "")
        summary = full.get("summary", "")
        action_items = full.get("actionItems", [])
        speakers = sorted(set(c.get("speaker", "?") for c in cues))
        duration_ms = cues[-1]["endOffset"] - cues[0]["startOffset"]
        duration_min = round(duration_ms / 60_000)

        metadata = {
            "meetingId": meeting_id,
            "transcriptId": transcript_id,
            "date": date_str,
            "name": event_name,
            "participants": participants,
            "speakers": speakers,
            "cueCount": len(cues),
            "durationMin": duration_min,
        }

        vtt = cues_to_vtt(cues, metadata=metadata)
        filepath.write_text(vtt)

        # Save metadata + summary + action items as JSON sidecar
        json_path = OUTPUT_DIR / f"{meeting_id}.json"
        if not json_path.exists():
            json_data = {
                **metadata,
                "start": start_str,
                "end": end_str,
                "summary": summary,
                "actionItems": action_items,
            }
            json_path.write_text(json.dumps(json_data, indent=2))

        new_count += 1
        print(f"  Saved: {filename} ({len(cues)} cues, ~{duration_min} min)")
        print(f"  Speakers: {', '.join(speakers)}")
        if summary:
            print(f"  Summary: {summary[:120]}...")
        print()

        time.sleep(0.3)

    print(f"Done. {new_count} new transcripts saved to {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()
