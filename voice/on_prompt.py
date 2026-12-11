#!/usr/bin/env python3
"""UserPromptSubmit hook: stop talking when you send a message, and remind Claude its reply will be heard.

Skipped (except for stopping speech) when a .voice-off file exists in the project folder.
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
# Claude Code sets CLAUDE_PROJECT_DIR for hooks; the fallback covers <project>/.claude/voice.
PROJECT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(HERE))

CONTEXT = (
    "Voice is ON in this folder: your final reply will be read out loud by the Mac. "
    "Keep it short (aim under 120 words) in plain spoken sentences: no tables, no headings, "
    "no file paths or links read out. Lead with the answer and end with one question or next step. "
    "If the user asks for a document, plan or file, write it to a file and say in one or two "
    "sentences what's in it. If the user says 'voice off', create the file .voice-off in the "
    "project folder; 'voice on' deletes it."
)


def main():
    try:
        sys.stdin.read()
    except OSError:
        pass
    subprocess.run(["pkill", "-x", "say"], capture_output=True)
    if os.path.exists(os.path.join(PROJECT, ".voice-off")):
        return
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": CONTEXT,
        }
    }))


if __name__ == "__main__":
    main()
