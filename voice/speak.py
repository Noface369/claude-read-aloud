#!/usr/bin/env python3
"""Stop hook: read Claude's last reply out loud with the Mac's built-in voice (free, no API).

- Turn it off: create a file named .voice-off in the project folder. Delete it to turn back on.
- Change the voice / speed / length: edit config.json next to this file.
- Test without sound:  echo '{"last_assistant_message":"**Hi**"}' | python3 speak.py --dry-run
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
# Claude Code sets CLAUDE_PROJECT_DIR for hooks; the fallback covers <project>/.claude/voice.
PROJECT = os.environ.get("CLAUDE_PROJECT_DIR") or os.path.dirname(os.path.dirname(HERE))
DEFAULTS = {
    "voice": "Reed (English (US))",
    "spanish_voice": "Paulina",
    "rate": 190,
    "max_chars": 1200,
}
SPANISH_WORDS = {
    "que", "de", "el", "la", "los", "las", "para", "con", "una", "por", "usted",
    "pero", "como", "esta", "este", "tu", "su", "sus", "muy", "también", "porque",
}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        with open(os.path.join(HERE, "config.json")) as f:
            cfg.update(json.load(f))
    except (OSError, ValueError):
        pass
    return cfg


def text_from_transcript(path):
    """Fallback: last assistant text in the session transcript (JSONL)."""
    last = ""
    try:
        with open(path) as f:
            for line in f:
                try:
                    entry = json.loads(line)
                except ValueError:
                    continue
                msg = entry.get("message") or {}
                if entry.get("type") != "assistant" or not isinstance(msg, dict):
                    continue
                content = msg.get("content")
                if isinstance(content, str) and content.strip():
                    last = content
                elif isinstance(content, list):
                    parts = [c.get("text", "") for c in content
                             if isinstance(c, dict) and c.get("type") == "text"]
                    if "".join(parts).strip():
                        last = "\n".join(parts)
    except OSError:
        pass
    return last


def clean(text):
    """Turn markdown into something that sounds natural when spoken."""
    text = re.sub(r"```.*?```", " (code on screen) ", text, flags=re.S)
    text = re.sub(r"[\U0001F000-\U0001FFFF☀-➿️]", "", text)  # emoji
    text = re.sub(r"!?\[([^\]]+)\]\([^)]*\)", r"\1", text)   # [text](link) -> text
    text = re.sub(r"https?://\S+", "", text)                  # bare links
    text = re.sub(r"/Users/\S+", "the file", text)            # long paths
    lines = []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("|"):
            if re.fullmatch(r"[|:\-\s]+", s):
                continue  # table separator row
            cells = [c.strip() for c in s.strip("|").split("|") if c.strip()]
            s = ", ".join(cells)
        s = re.sub(r"^#{1,6}\s*", "", s)            # headings
        s = re.sub(r"^\s*[-*•]\s+", "", s)          # bullets
        s = re.sub(r"^>\s*", "", s)                 # quotes
        if not re.search(r"[.!?:;,]$", s):
            s += "."                                # pause at line ends
        lines.append(s)
    text = " ".join(lines)
    text = re.sub(r"`([^`]+)`", r"\1", text)                  # inline code
    text = re.sub(r"(\*\*|__|\*|~~)", "", text)               # bold, italics, strike
    text = re.sub(r"\s*[—–]\s*", ", ", text)                  # dashes -> pause
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([.,!?;:])", r"\1", text)              # no space before punctuation
    return text


def cap(text, max_chars):
    if len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
    if end > max_chars // 3:
        cut = cut[: end + 1]
    return cut.rstrip() + " The rest is on your screen."


def is_spanish(text):
    words = re.findall(r"[a-záéíóúñü]+", text.lower())
    if len(words) < 6:
        return bool(re.search(r"[¿¡ñ]", text))
    hits = sum(1 for w in words if w in SPANISH_WORDS)
    return hits / len(words) > 0.12


def installed_voices():
    try:
        out = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return set()
    names = set()
    for line in out.splitlines():
        m = re.match(r"^(.+?)\s{2,}[a-z]{2}_[A-Z]{2}", line)
        if m:
            names.add(m.group(1).strip())
    return names


def main():
    dry_run = "--dry-run" in sys.argv
    if os.path.exists(os.path.join(PROJECT, ".voice-off")) and not dry_run:
        return
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    text = data.get("last_assistant_message") or ""
    if not text and data.get("transcript_path"):
        text = text_from_transcript(data["transcript_path"])
    cfg = load_config()
    spoken = cap(clean(text), int(cfg["max_chars"]))
    if not spoken:
        return
    voice = cfg["spanish_voice"] if is_spanish(spoken) else cfg["voice"]
    if dry_run:
        print("VOICE:", voice)
        print(spoken)
        return
    subprocess.run(["pkill", "-x", "say"], capture_output=True)  # stop any earlier reply
    path = os.path.join(tempfile.gettempdir(), "claude-voice-reply.txt")
    with open(path, "w") as f:
        f.write(spoken)
    cmd = ["say", "-r", str(cfg["rate"]), "-f", path]
    if voice in installed_voices():
        cmd[1:1] = ["-v", voice]
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)  # keep talking after the hook exits


if __name__ == "__main__":
    main()
