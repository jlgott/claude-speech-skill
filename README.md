# claude-speech-skill

**Windows only. English only.**

Talk with Claude Code: you speak, it answers aloud. This repository is only the glue, as two
skills, `/speech-on` and `/speech-off`. The work is done by two independent programs:

- [talkback](https://github.com/jlgott/talkback-tts): reads Claude's final replies aloud. It
  watches the keyboard for its stop key.
- [holdsay](https://github.com/jlgott/holdsay-stt): push-to-talk dictation. It uses the
  microphone while its key is held. Optional.

Both run offline after setup.

## Needs

Windows, [Git for Windows](https://git-scm.com/download/win) (for Git Bash) and
[uv](https://docs.astral.sh/uv/).

## Install

Copy the two folders in `skills/` into `~/.claude/skills/`. Keep both: `speech-off` uses the
scripts of `speech-on`. In Git Bash, from this repository:

    mkdir -p ~/.claude/skills
    cp -r skills/speech-on skills/speech-off ~/.claude/skills/

Or link them, so that a `git pull` updates them. In PowerShell, from this repository:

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
