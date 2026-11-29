# AI conversation

- `claude_session_transcript_redacted.zip`: the complete raw session transcript (JSONL) exported from the Claude Code
  desktop app, including tool calls, failed attempts and corrections.
- `conversation.md`: a readable rendering of the same conversation (tool results truncated).

An API key pasted during the session was **redacted** from both files (searched for and verified absent). The transcript
covers the work up to the moment of export; later turns are not included unless the export is regenerated with
`python scripts/export_conversation.py <new export zip>`.
