# claude-speech-skill

**Windows only. English only.**

Talk with Claude Code: you speak, it answers aloud. This repository is only the glue, as two
skills, `/speech-on` and `/speech-off`. The work is done by two independent programs:

- [talkback](https://github.com/jlgott/talkback-tts): reads Claude's final replies aloud. It
  watches the keyboard for its stop key.
- [holdsay](https://github.com/jlgott/holdsay-stt): push-to-talk dictation. It uses the
  microphone while its key is held. Optional.

Both run offline after setup.

## Install

You need Windows, [Claude Code](https://code.claude.com),
[Git for Windows](https://git-scm.com/download/win) (for Git Bash) and
[uv](https://docs.astral.sh/uv/). If uv is missing, the skill offers to install it.

1. In Git Bash, download this repository and copy its two skills:

       git clone https://github.com/jlgott/claude-speech-skill
       cd claude-speech-skill
       mkdir -p ~/.claude/skills
       cp -r skills/speech-on skills/speech-off ~/.claude/skills/

2. Start a new Claude Code session and type `/speech-on`.
3. Answer its questions. It looks for talkback and holdsay on this machine first, and asks before
   it downloads what is missing and before it changes `settings.json`.
4. Start holdsay, in its folder: `uv run holdsay`. talkback starts by itself.
5. Hold Left Ctrl, speak, let go. Say "enter" at the end to send. Claude answers aloud; tap Left
   Ctrl to stop it.

Both programs watch the keyboard for Left Ctrl, and security software may ask about that. On a
work machine, check with your IT team first.

To update: `git pull`, then copy the two folders again. Keep both folders: `speech-off` uses the
scripts of `speech-on`.

Or link the folders in place of copying, so that a `git pull` is enough. In PowerShell, from this repository:

    foreach ($name in "speech-on", "speech-off") {
        New-Item -ItemType Junction -Path "$HOME\.claude\skills\$name" -Target "$PWD\skills\$name"
    }

If `CLAUDE_CONFIG_DIR` is set, use that folder in place of `~/.claude`.

## Use

    /speech-on                 turn speech on
    /speech-on female 1.5      and choose the voice and speed (0.5 to 2.0)
    /speech-off                turn it off and stop talking

The first time, Claude searches this machine for the two programs and uses the copies it finds. It
downloads only what is missing, and asks before it downloads or installs anything, and again before it changes `settings.json`.

## What setup changes

- `~/.claude/settings.json`: a `Stop` hook that speaks the reply and a `SessionStart` hook that
  repeats the speech rules. A backup is made next to it (`settings.json.speech-backup-*`).
- `~/.claude/speech-config.json`: where the two programs are.
- `~/.claude/speech-enabled`: exists while speech is on.

After moving talkback or the skill folders, run `/speech-on` again. If the skill folders moved,
also run `setup` again (ask Claude), so that the hooks point to the new place.

## Uninstall

    /speech-off
    bash ~/.claude/skills/speech-on/scripts/speech.sh remove
    rm -r ~/.claude/skills/speech-on ~/.claude/skills/speech-off

`remove` takes out the two hooks and the config. It never deletes talkback or holdsay.
For linked folders, delete the two links in place of the last line:
`cmd //c rmdir "$(cygpath -w ~/.claude/skills/speech-on)"`, and the same for `speech-off`.

## License

MIT (see `LICENSE`).
