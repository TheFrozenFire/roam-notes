# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository Purpose

Personal work notes, meeting transcripts, and knowledge management — powered by Roam (ro.am) transcript processing and Claude Code automation.

## Organizational Context

<!-- Customize these for your org -->
- **Company:** CHANGEME
- **Role:** CHANGEME
- **Focus Areas:** CHANGEME

## Notes Processing

`Notes.md` contains unstructured notes. **Do not modify unless explicitly asked.**

When asked to "process my notes":
1. Read Notes.md
2. Extract information that has a clear destination (e.g., questions → Questions.md)
3. `**` denotes a high-priority note
4. Ask me questions about high-priority (or clearly important) notes
5. Leave ambiguous content in Notes.md

## Question Tracking

When a message is prefixed with `QUESTION:`, add it to `Questions.md`:
1. Parse the question and any context provided
2. Add to the appropriate category under "Open Questions"
3. When an answer is found, move to "Answered" section with the answer and source

## Task Tracking

When a message sounds like a task or status update (e.g., "I asked X for Y", "Need to do Z"):
1. Check `Tasks.md` for existing related tasks
2. Update status if task exists, or add new task if it doesn't
3. Use status markers: `[ ]` not started, `[~]` in progress, `[x]` complete, `[>]` moved to external tracker

## Journal

When a message is prefixed with `JOURNAL:`, append it to today's journal:
1. File location: `journal/{YYYY}-W{WW}/{MM-DD}.md` (e.g., `journal/2026-W01/01-06.md`)
2. Create the file if it doesn't exist (with date header)
3. Create a structured summary with relevant context from recent conversation/work
4. Include the user's original raw text at the bottom under "Raw Notes"
5. Ask user to confirm the draft is correct before writing

## Ideas

When a message is prefixed with `IDEA:`, add the idea to `Ideas.md`:
1. Place under the appropriate category
2. Add as a markdown list item (`- `)
3. Keep the idea text exactly as written (no summarizing or restructuring)
4. Create new categories if needed

## Meeting Notes

When taking notes during a 1:1 or meeting:
1. Create or update the person's file in `1-on-1/` (e.g., `1-on-1/alice.md`)
2. Add a dated section with approximate start time (e.g., `### 2026-01-06 (~12:03 PT)`)
3. Capture notes in structured format as they come in (topics, blockers, action items, etc.)
4. Include the user's raw messages at the bottom under "Raw notes:"

## Roam Transcripts

Roam (ro.am) is a virtual office / video meeting tool. Meeting transcripts are downloaded via `roam/main.py` using the official Roam REST API.

**Downloading new transcripts:**
```bash
cd roam && uv run main.py
```
- Fetches all meeting transcripts via `api.ro.am/v0/transcript.list` and `transcript.info`
- Saves VTT files to `roam/transcripts/` with format `{meetingId}.vtt` (UUID-based for deterministic dedup)
- Each VTT includes a `NOTE metadata` block with JSON containing: meetingId, transcriptId, date, name, participants, speakers, cueCount, durationMin
- Saves JSON sidecar files with summary, action items, and full metadata
- Idempotent: skips already-downloaded files (keyed by meetingId)
- Auth: requires `ROAM_TOKEN` in `.env` (get from https://developer.ro.am)

**When asked to "sync transcripts" or "download new transcripts":**
1. Run `cd roam && uv run main.py`
2. Report how many new transcripts were downloaded

**When asked to "process transcripts" or "summarize new meetings":**
1. Sync transcripts first (run the scraper)
2. Read `roam/transcripts/.processed` to see which meeting IDs have already been processed
3. For each unprocessed VTT (UUID-named) in `roam/transcripts/`:
   a. Read the VTT file (or JSON sidecar for summary/action items)
   b. Classify the meeting type (standup, 1:1, project sync, knowledge share, etc.)
   c. Generate a structured summary
   d. Route extracted information to the appropriate destination:
      - **Action items / TODOs** → `Tasks.md` (under appropriate section)
      - **Open questions** → `Questions.md` (under appropriate category)
      - **1:1 content** → `1-on-1/<person>.md` (matched by participant names + meeting title)
      - **Project-specific updates** → `projects/<project>.md` (matched by meeting title/content)
      - **Ideas / proposals** → `Ideas.md`
      - **Cultural observations** → `Culture.md`
      - **General meeting summaries** → `journal/` (dated entry). Include a reference to the transcript (e.g., `See [Meeting Name](../roam/transcripts/{id}.vtt)`). Journal content varies by meeting type:
        - **Group meetings** (syncs, standups, knowledge shares): Focus on YOUR contributions — positions taken, action items committed to, ideas proposed, and decisions influenced. Don't summarize the full meeting; just capture what you said/did.
        - **1:1 meetings**: More detailed notes covering the full conversation — topics discussed, decisions made, commitments made, and any follow-up actions.
   e. Add the meeting ID (UUID, without .vtt extension) to `roam/transcripts/.processed`
4. Skip very short transcripts (< 5 cues) - these are usually brief/accidental recordings
5. For daily standups, extract only notable items (blockers, decisions, announcements) - don't create full summaries
6. Use parallel Task agents for batch processing when many transcripts need processing

**When asked to summarize a specific meeting:**
1. Find the matching VTT file in `roam/transcripts/` by reading the NOTE metadata block (contains date, name, participants) or by grepping for the meeting name across VTT files
2. Read it and produce a structured summary

**Meeting type classification:**
<!-- Customize these for your recurring meetings -->
- **Standup** → daily standup; extract blockers/decisions only
- **1:1 meetings** → route to `1-on-1/<person>.md`
- **Weekly Sync** → general project updates
- Other meetings → classify by content

**Transcript file conventions:**
- Files are named `{meetingId}.vtt` (UUID from Roam API)
- Each file starts with a `NOTE metadata` JSON block containing date, name, participants, speakers, cueCount, durationMin
- JSON sidecar files (`{meetingId}.json`) contain summary, action items, and full metadata
- Speaker attribution in cues: `<v Speaker Name>text`
- Timestamps are relative to meeting start (not wall clock)
- Some meetings may have very short transcripts (< 5 cues) from brief conversations

## Notes Organization

- `Questions.md` - Structured list of open and answered questions
- `Tasks.md` - Personal task tracking
- `Ideas.md` - Raw ideas captured verbatim (IDEA: prefix)
- `Culture.md` - Org and team cultural norms, individual preferences
- `Notes.md` - Unstructured notes (do not modify unless asked)
- `projects/` - Project-specific notes; prefer a top-level doc (`project-name.md`) with an adjacent folder (`project-name/`) for additional files when needed
- `1-on-1/` - Notes and questions for 1:1 meetings (e.g., `1-on-1/alice.md`)
- `journal/` - Daily work journals, organized by year-week (e.g., `journal/2026-W01/01-06.md`)
- `roam/` - Roam transcript scraper and downloaded meeting transcripts (`roam/transcripts/*.vtt`)
