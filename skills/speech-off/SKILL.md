---
name: speech-off
description: Turn off speech, so that Claude's replies are no longer read aloud, and stop what is being said. Use when the user asks to turn off voice, speech or text-to-speech, or to be quiet.
allowed-tools: Bash(bash "${CLAUDE_SKILL_DIR}/../speech-on/scripts/speech.sh" off)
shell: bash
---
!`bash "${CLAUDE_SKILL_DIR}/../speech-on/scripts/speech.sh" off`

Speech is now off. The speech rules no longer apply. Reply with exactly: "Speech is off." and nothing else.
