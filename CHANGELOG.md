# 0.1.5 · Direct prompt generation

- Replace the one-sentence editing instruction with task-specific guidance and structured drafting for short briefs.
- Retry repetitive drafts once before insertion. Keep direct generation separate from plain dictation.
- Resolve common spoken duration corrections and filter several common unrequested additions from structured drafts.

# 0.1.4 · Voice ball and shortcut recovery

- Show the ball after setup, expand into a live recording bar, and provide stop, cancel and right-click Paste last.
- Double-tap the hold shortcut for hands-free input. Retry unavailable global shortcuts and show outstanding conflicts in Settings.
- Default to automatic placement in recognized Windows text editors. Preserve the safety checks for protected or changed fields and never simulate Enter.

# 0.1.3 · Direct generation and ChatGPT drafts

- Generate a clear prompt immediately by default. Optional interviews remain available under Prompts.
- Route voice sessions to a verified ChatGPT composer on Windows. Recheck the focused document, selection, caret and existing draft before a single paste. Never simulate Enter.

# 0.1.2 · Interview recovery

- Constrain the local interview decoder to the decision schema. Normalize optional fields and keep only one question at a time.
- If the model still returns unusable decisions after a retry, generate a review-only draft from the original conversation. This recovery path cannot automatically write to an editor.
- Keep failed input available in memory, including speech transcripts. Expose Retry and Generate now on the first turn and clear pending text on reset or private-session exit.

# 0.1.1 · Microphone compatibility

- Open the microphone at its advertised rate and negotiate fallback rates and channel counts on the same device. This resolves PortAudio -9997 on the tested Windows WASAPI endpoint.
- Convert multichannel input to mono with a continuous, local PyAV resampler. Deliver 512-sample frames at 16 kHz to the meter, Silero VAD and Whisper. Preserve audio buffered at release.
- Include native sample-rate probing and an offline conversion check in the runtime diagnostic.

# 0.1.0 · Windows preview

- Introduced local language, speech, Silero and multilingual embedding engines.
- Added guided interviews, platform and category templates, prompt editing and versioned history.
- Reworked the shell around a microphone, keyboard-accessible action rows, grouped settings and responsive layouts.
- Replaced the initial floating bar with a compact voice ball and an optional review caption.
- Added private sessions, My AI, per-user storage controls, explicit feedback, training consent, and optional adapter support.
- Added Windows build tooling, native installer definition and multi-host CI configuration.
- Buffered audio during cold detector startup. Releasing any part of the configured chord ends capture. A typed brief cannot trigger hands-free recording.
- Bound delayed insert approvals to the original target, cancellation event and draft. Verify the expected UTF-16 caret advance and surface partial writes for review.

## Windows distribution on E

The two local 0.1.5 builds remain unchanged. The separate Colab preview uses a per-user GPU session for prompt generation. See [connection and notebook instructions](docs/COLAB.md). Run `python -m scripts.colab_bundle` and place the generated notebook beside the newly built executable to expose the Colab controls. Include current QML files. No Google OAuth registration or live GPU validation is included.
