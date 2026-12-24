---
name: speech-on
description: Turn on speech, so that Claude's final replies are read aloud, and set it up on first use. Use when the user wants to talk with Claude Code, hear replies, turn on voice, speech, text-to-speech or dictation, or change the voice or speed (male or female, and a speed such as 1.5).
argument-hint: "[male|female] [speed 0.5-2.0]"
allowed-tools: Bash(bash "${CLAUDE_SKILL_DIR}/scripts/speech.sh" on *)
shell: bash
---
The speech script has already run. This is its output:

<speech-script-output>
!`bash "${CLAUDE_SKILL_DIR}/scripts/speech.sh" on $ARGUMENTS`
</speech-script-output>

Do not run the script again except where a step below says to. Do the one case that fits.

## The output says SPEECH IS ON

The rules in the output apply from now on. Reply with exactly: "Speech is on." and nothing else. If the output also shows an error (a bad voice or speed), add one sentence that says so.

## The output says WINDOWS ONLY

Say that speech is for Windows only for now, and stop.

## The output says SETUP NEEDED

Go in order, in short plain steps. A "no" at any question is final: do not do that part.

The script is `"${CLAUDE_SKILL_DIR}/scripts/speech.sh"`, run with `bash`.

1. Say what was found and what is missing. Say what each program does:
   - **talkback** reads Claude's replies aloud. It watches the keyboard for its stop key (Left Ctrl).
   - **holdsay** types what the user says. It uses the microphone while its key (Left Ctrl) is held, and watches the keyboard for that key.
   - Both run offline after setup, on Windows and in English only.

   If a program has several matches, ask which one to use.
2. **Never download a program that is already here.** Use a found copy, wherever it is. Before you call one missing:
   - If the output says that the search did not run or did not finish, it proves nothing. Ask the user whether they already have the program and where, and check that folder.
   - Look at the target folder. If a `talkback-tts` or `holdsay-stt` folder is already there, do not clone over it: look inside, and use it if its `pyproject.toml` has the right name.
   - If uv is reported missing, check `command -v uv` and `~/.local/bin/uv` first.
3. **Ask before anything is downloaded or installed**, and name exactly what and where:
   - uv, only if it is missing: `winget install --id astral-sh.uv`. Python, only if the output says none was found: `uv python install`.
   - `https://github.com/jlgott/talkback-tts` and `https://github.com/jlgott/holdsay-stt`, only those not found, into a named target folder. Suggest one next to the user's other projects.
   - `uv sync` in each program folder, which downloads its Python libraries. A found program that the output does not list under "With a .venv already" needs this too.

   Each program is optional on its own: the user can decline holdsay.
4. After a yes, if uv was missing: install it, then run `bash "${CLAUDE_SKILL_DIR}/scripts/speech.sh" find` before any clone, because the programs may already be here. Then, only for what is still missing: `git clone <url> "<folder>"`, then `uv sync --directory "<folder>"`. If a clone fails because the repository is private or not reachable, say so plainly and stop. A uv that was just installed may not be on PATH yet: look in `~/.local/bin`, or ask the user to restart Claude Code.
5. **Ask before changing `settings.json`**: say that two hooks are added (one speaks each reply, one repeats the speech rules in new sessions) and that a backup is made. After a yes:
   - `bash "${CLAUDE_SKILL_DIR}/scripts/speech.sh" setup --talkback "<folder>" --holdsay "<folder>"` (leave out `--holdsay` if declined). Check that it printed "config saved".
   - `bash "${CLAUDE_SKILL_DIR}/scripts/speech.sh" on $ARGUMENTS`, then follow the rules it prints.

   Without talkback there is nothing to set up: skip this step.
6. Say how to start holdsay, if installed: `uv run holdsay` in its folder. Do not start it without asking. Say that there are two icons by the clock, a microphone (holdsay) and a loudspeaker (talkback, from its first speech). Windows may put them under the ^ arrow; drag them onto the taskbar to keep them visible. The loudspeaker's menu has voice and speed.
