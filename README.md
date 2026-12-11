# Claude Read Aloud

Two small [Claude Code](https://claude.com/claude-code) hooks that make Claude talk back. When Claude finishes a
reply, your Mac reads it out loud with its own built-in voice. Free: no API key, no account, nothing leaves your Mac.

## Why I built it

I talk to Claude Code with its `/voice` dictation, and I wanted it to answer out loud too, like a call. Markdown
sounds terrible when a computer reads it ("pound pound Done, asterisk asterisk"), and long answers run on forever. So
these hooks clean the text up first, keep it short, and ask Claude to write replies that are meant to be heard.

## What it does

- **Reads Claude's final reply out loud** when its turn ends (`Stop` hook), using macOS `say`.
- **Cleans it for the ear:** code blocks become "(code on screen)", links, web addresses, emoji, headings, bullets
  and bold marks are dropped, and tables are read as plain lists.
- **Keeps it short:** stops at a sentence end after about 1,200 characters and says "The rest is on your screen."
- **Speaks Spanish in a Spanish voice** when the reply is in Spanish.
- **Stops talking the moment you send your next message** (`UserPromptSubmit` hook).
- **Tells Claude its reply will be heard,** so it answers in short spoken sentences with no tables or file paths.
- **"Voice off" / "voice on" per project:** say it to Claude and it creates or deletes a `.voice-off` file in the
  project folder.

Example. Claude writes:

````markdown
## Done
I fixed the **login bug** in [auth.ts](src/auth.ts).
```js
console.log(1)
```
````

You hear: "Done. I fixed the login bug in auth.ts. (code on screen)."

## Requirements

- macOS (uses the built-in `say` command)
- Python 3 (`python3`, standard library only)
- Claude Code

## Install

**For one project:** copy the `voice` folder into the project's `.claude` folder, so you have
`<project>/.claude/voice/speak.py`. Then add this to `<project>/.claude/settings.json`:

```json
{
  "hooks": {
    "UserPromptSubmit": [
      { "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/voice/on_prompt.py\"", "timeout": 5 }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/.claude/voice/speak.py\"", "timeout": 10 }] }
    ]
  }
}
```

**For every project:** put the `voice` folder at `~/.claude/voice/` and add the same hooks to
`~/.claude/settings.json`, with the commands pointing at `~/.claude/voice/on_prompt.py` and
`~/.claude/voice/speak.py`. "Voice off" still works per project.

## Settings

Edit `voice/config.json`:

| Setting | What it does | Default |
|---|---|---|
| `voice` | The English voice (see `say -v '?'` for what's installed) | `Reed (English (US))` |
| `spanish_voice` | The voice for Spanish replies | `Paulina` |
| `rate` | Words per minute | `190` |
| `max_chars` | How much to read before "The rest is on your screen" | `1200` |

If a voice isn't installed, it falls back to your Mac's default voice. Better voices can be downloaded for free in
System Settings > Accessibility > Spoken Content > System Voice > Manage Voices.

## Test it without sound

```bash
echo '{"last_assistant_message":"**Hi** there, all done."}' | python3 voice/speak.py --dry-run
```

## Remove it

Delete the `voice` folder and the two hook entries in `settings.json`.

## License

MIT. Built with Claude Code.
