# Test results

## Direct prompts · 0.1.5

89 tests passed on Windows x64. Targeted lint passed for the generator and quality tests. Repository-wide lint still reports style issues in other files. The packaged startup check reported 103 MiB peak on repeat launch. The synthetic 48 kHz voice replay used Whisper Small and Lite on CPU. It produced a 695-character prompt and exactly one verified edit in a Windows fixture in 26.015 seconds, including 2.62 seconds of recognition. The test also checked undo. This was not a live microphone or ChatGPT test. Model output varies and may add unsupported details.

Windows x64 developer preview, 26–27 December 2026. Single host.

## Voice controls · 0.1.4

All 83 automated tests passed. The portable ZIP passed its integrity check.

- Verified that the five configured Windows shortcuts were available before launching the executable. During a controlled test another process held Ctrl + Alt + Space through startup and then released it. Five seconds later all five were registered, including Ctrl + Alt + Space. A repeat check confirmed the running app and all five registrations. No microphone activation or system-wide keystrokes were used.
- Verified simulated Windows hotkey dispatch, hold and release, double tap, and registration conflict recovery. Physical keystrokes during real microphone capture, physical voice ball clicks and insertion on live ChatGPT, Claude and Gemini remain unverified. Operating system permissions and accessibility limits still apply.

## Direct generation and ChatGPT routing · 0.1.3

- 81 automated tests passed. Packaged checks confirmed Windows UI Automation availability, 48 kHz conversion and local inference. After adjusting the Lite estimate, a separate synthesized speech replay through Small and Lite reached a disposable Windows EDIT in 13.469 seconds. This is a controlled test and does not measure live ChatGPT latency.

- A real Balanced CPU run produced a finished prompt with no interview for both a brief receptionist idea and a detailed offline timer. The timer prompt retained the corrected 30-minute duration, 5-minute break and no-account requirement. The model may still add assumptions to sparse requests.
- An isolated offline Edge editor exposed the same prompt-textarea identifier and contenteditable role used by the integration. The fixture allowed only its own local file URL for that test. A two-line paste generated a single input event, refused repeat delivery and restored the immediately preceding clipboard formats. Earlier testing left sample text on the clipboard before marker and restoration fixes. No live ChatGPT page, signed-in session or physical microphone was used. A successful fixture does not guarantee the live page exposes matching accessibility properties.

## Interview recovery · 0.1.2

- 67 tests passed. The rebuilt executable passed both startup checks, confirmed 48 kHz microphone format support and 16 kHz conversion, ran the offline diagnostic, and reopened at the original Windows path. The portable archive passed CRC and executable equality checks.
- Reproduced malformed structured output, duplicate questions, nulls, string-valued arrays, and first-turn failure in isolated automated tests. Verified that the UI repopulates the text field and shows Retry and Generate now, and that reset and ending a private session remove the retained input. A recovered draft cannot trigger automatic insertion.
- With a sample receptionist request, the local Qwen3 4B Balanced model asked about required tasks. The Lite model asked about the business and used the next turn to generate a prompt for a dental clinic. The original failed utterance and model response were unavailable.

## Microphone compatibility · 0.1.1

- The selected Windows WASAPI input rejected 16,000 and 44,100 Hz with PortAudio -9997 and advertised 48,000 Hz. The revised capture function opened a 48,000 Hz mono input with 1,536 samples per block. It was closed without starting capture. No live audio was collected.
- The full suite passed 60 checks. New coverage includes rate fallback, mono and stereo at 8, 16, 44.1, 48 and 96 kHz, irregular callback sizes, final buffered samples, unsupported formats, and the five-second test path.
- Replayed the synthetic speech file at 48 kHz through the updated worker. Small dictation completed a single verified native edit in 7.266 seconds from simulated release. The test provided input samples and target identity and checked undo. No accuracy or latency claims for live microphone use follow from this replay.
- Repeated the 48 kHz replay with Whisper Small and the Lite language model. A 161-character prompt reached the isolated native control in 28.469 seconds. Surrounding text, duplicate-event suppression and one-step undo passed.
- The 0.1.1 packaged diagnostic confirmed a 48,000 Hz supported input format, local 48-to-16 kHz resampling, voice detection, an empty transcript for silence, 384-dimensional embeddings and local generation. Two offscreen smoke startups used about 102 MiB each. The normal Windows application also launched successfully after replacement.

## Original run log · 0.1.0

- 45 pytest checks cover interactive controller cancellation, private history isolation, data protection, memory quotas, adapter validation gate, feedback and backup, hardware planning, prompt states, malformed JSON, QML compilation, model resume and corruption, microphone errors, buffered release, dispatch and insertion.
- Native Windows smoke test completed at 150% scaling. The screenshot harness used temporary profile data without an active microphone, live hotkeys, or tray. Review [screens](docs/screenshots/views.png), [onboarding](docs/screenshots/wizard.png) and [editor](docs/screenshots/editor.png).
- An isolated Windows multiline EDIT received Hindi, Telugu, a newline and emoji in the middle of existing text. One undo restored the original document. The harness supplied the specific test target. One sample took approximately 31 ms for the native edit. This does not measure speech-to-insertion latency.
- A controller-level Windows replay fed the synthesized SAPI recording to the capture callback in 512-sample blocks. With automatic insertion enabled for the test only, Small dictation took 7.109 s from simulated release to the verified edit. Small plus Lite in Prompt mode took 29.781 s for a 161-character draft. The first target was too short and lacked vertical scrolling. The app correctly reported an unconfirmed edit. Replaying into a scrolling Windows EDIT preserved the surrounding words, inserted once, ignored a repeated release and restored the original on one undo. These numbers include verification and model loading, with packaging running concurrently. The fixture substituted input and focused-target discovery. Real microphone, shortcut timing and third-party application focus remain unverified.
- The packaged self-test loaded Lite and Base, recognized silence as empty, detected 5 input endpoints, ran Silero, returned the expected next number, verified DPAPI roundtrip and computed a 384-element E5 embedding.
- A synthetic Windows SAPI file saying “Create a website for a dental clinic” was recognized by both Whisper profiles. Silero detected 58 voiced frames. No live audio was recorded. Recognition for this file was 2.16 s with Base and 5.55 s with Small. No word error rates, accent coverage or microphone latency claims follow from this test.
- For an English dental application query, cosine values for English, Hindi and Telugu dental software snippets were 0.909, 0.886 and 0.868. An unrelated photography passage was 0.783. This checks retrieval ordering only.

## Measurements

| Run | Result |
| --- | --- |
| Native Qt welcome smoke | 213.8 MiB process RSS, 0.81 s in-app probe |
| Final Windows executable in offscreen Qt | 101.9 and 101.7 MiB RSS at probe, 1.44 s and 0.79 s in-app startup, 2.25 s and 1.53 s process lifetimes |
| Offscreen first and repeat launches | 92.8 MiB process RSS at probe, 1.53 s and 1.56 s process lifetimes |
| Balanced 4096, 6 CPU threads, interview plus forced generation | 76.47 s wall, 4,878 MiB peak process RSS, 3.17 s load, 15.72 s interview first token and 13.02 s final first token, 4.4 and 6.3 tokens/s |
| Lite 4096 with Qt and SQLite after prompt fixes | 26.58 s wall, 1,929 MiB peak, 0.99 s load, 3.91 s final first token and 24.2 tokens/s |
| Balanced CPU | 533% on a scale of 100% per logical processor, about 5.3 busy logical processors |

The startup probe includes a 200 ms timer. The first launch is not an OS cache flush. Process lifetimes include teardown. Native idle was sampled during startup with no active models. Balanced measurements used the language-engine script before the final generation instructions changed. The numbers exclude concurrent full speech, embedding and GPU load. A sustained 7 GiB upper limit and a complete hands-free latency budget have not been established. The UI flow test used an isolated Qt event loop and a typed brief, followed by a detailed reply and Generate now.

## Issues found

The newest tested Windows CPU wheel failed an instruction probe. 0.3.19 worked and is pinned. Initial Lite behavior sometimes skipped clarification and echoed internal JSON. The final test asked a question and produced a standalone prompt after changing the generation input and adding validation. A test loop using Qt blocking waits starved worker progress and timed out. The replacement loop allows worker execution, and the harness closes SQLite even on failure. A release race in audio capture was corrected and regression tested.

## Reproduce from the repository root

Use the isolated Python interpreter and run the following modules. The flow and speech scripts take the user-data directory containing the models folder. Integration checks require installed test profiles. Speech synthesis is Windows specific.

```
python -m pytest -q
python -m app.main --smoke --screens
python -m scripts.inspect_layout
python -m scripts.startup
python -m scripts.startup dist/PromptFlowAI/PromptFlowAI.exe
python -m scripts.benchmark
python -m scripts.flow_check "path/to/PromptFlowAI"
python -m scripts.test_speech "path/to/PromptFlowAI" Small
python -m scripts.check_voice_edit "path/to/PromptFlowAI"
python -m scripts.check_voice_edit "path/to/PromptFlowAI" --prompt
python -m scripts.test_retrieval "path/to/PromptFlowAI"
```

A complete live recording, hold/release, speech interruption, auto-insertion in real third-party applications, Windows installer installation and removal, LoRA training, signed releases and macOS/Linux runs are pending. No messages were sent to another application or person.

Windows Colab preview — 97 pytest tests passed including stubbed Colab transport, GPU selection, session cleanup and code/data separation. Two packaged offscreen launches on E per portable app, about 112 MiB Colab and 107 MiB local peak at startup. No live Google OAuth or GPU run. Installer was not installed in this pass.
