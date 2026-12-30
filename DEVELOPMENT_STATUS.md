# Continuation record · 0.1.5 Windows preview

Updated the original portable path. Direct Prompt mode now expands short requests and retries echoes. Dictation is unchanged. See tests/test_quality.py. Continue evaluating factual fidelity, latency and mixed-language corrections on both local models. Live ChatGPT and physical microphone verification remain outstanding.

## 0.1.4

The existing portable executable and QML were updated in place. The Windows registration test successfully reproduced a transient Ctrl + Alt + Space conflict during launch and verified that the shortcut was reclaimed after the conflict cleared. The result was checked twice. The default voice workflow uses automatic insertion for verified targets. The installed app does not require an Insert click on that path.

Version 0.1.3 defaults to immediate generation and enables placement in a verified ChatGPT input on Windows. The user requested in-place upgrades at dist/PromptFlowAI/PromptFlowAI.exe. Keep this path. The local Edge test uses a controlled offline fixture. Live ChatGPT verification remains outstanding. The UI Automation implementation requires comtypes and its generated UIAutomationClient module. See scripts/probe_composer.py, tests/test_direct.py and TEST_RESULTS.md. The Lite estimate is 2 GiB based on measured application RSS. The 1.25 GiB safety reserve remains.

## Previous build

The current portable build is updated in place at dist/PromptFlowAI/PromptFlowAI.exe. Keep this launch path. Interview generation now applies the Pydantic decision schema to llama.cpp, retains pending text in memory and falls back to a draft requiring review when structured clarification fails twice. 67 tests passed for 0.1.2. See TEST_RESULTS.md for regression and live-model coverage.

The microphone compatibility update replaces fixed 16 kHz input with device-rate capture and streaming conversion. The user's selected WASAPI device opened at its advertised 48 kHz. Audio replay and automated test results are in TEST_RESULTS.md. The original application settings and model files stay in place.

Version 0.1.1 was staged with `python packaging/build.py --stage`, verified, and promoted to dist/PromptFlowAI at the original portable path. The previous 0.1.0 directory was retained locally under .build/portable-0.1.0 for rollback. Use the 0.1.1 installer for fresh installs.

The runnable project lives at the repository root. The isolated CPython 3.11 environment is in .venv. A CPU wheel for llama-cpp-python 0.3.19 is pinned. Do not upgrade it without a native instruction probe. Balanced, Small, Lite, Base and Memory were downloaded and verified in the Windows user's application data directory. They are excluded from source and installers. Current installed model coverage is recorded in TEST_RESULTS.md.

## Current handoff

The Windows build includes the hold-release, microphone activation and delayed insertion fixes. 60 automated checks passed. Release files include the unsigned setup executable, a standalone directory, a source archive and SHA256SUMS.txt under dist. See TEST_RESULTS.md for conditions and timings.

- The latest UX decision is a non-activating, draggable 32 px voice ball with a review caption. Direct insertion is explicitly enabled by the user, with a separate opt-in for automatic delivery. No sending or submission. Hold Ctrl+Alt+Space on Windows or use Ctrl+Alt+D for hands-free. Direct targeting currently fails closed outside recognized native multiline editors.
- The dashboard, settings, history, model manager, templates, My AI, personal storage, privacy, prompt profiles and speech pipeline are wired. The OS controls native speech. The basic microphone detector is Silero. Feedback adjusts ranking and can suggest length preferences. The user must explicitly approve an interaction for indexing or training. LoRA training is experimental source tooling. No adapter is active.
- Tests and screenshots are documented in TEST_RESULTS.md. The current build is an unsigned preview. No public upload, repository publishing, signing, startup registration or installer installation was performed.
- To rebuild on this machine, use .venv\Scripts\python packaging/build.py then .build\inno\tools\ISCC.exe packaging\windows.iss. The latter is the locally obtained, signature-checked compiler. Output is in dist. The catalog script uses metadata in .build. Do not regenerate the pinned catalog without reviewing changed revisions.

## Next verification and engineering work

1. Test physical input with consent, push-to-talk timing, interruption behavior, noise, live SAPI playback, speaker switching, long ideas, and language recognition with labeled recordings. Capture release-to-insert timings and verify real global hotkeys across displays. No live user recording has been made.
2. Verify focus and selection handling in disposable instances of Notepad and other applications. Add robust accessibility adapters for browser composers, VS Code, macOS and Linux before enabling wider insertion. Verify document identity and handle changes that leave the same title, character count and caret offset. Preserve copy fallback for uncertain targets.
3. Run CI on native macOS and Linux hosts. Check platform wheel availability and packaging resources, hardware acceleration, startup, platform permissions, signing, clean install and uninstall, and license obligations. Release checklist in docs/RELEASE.md.
4. Qualify CUDA training with the exact PEFT, Transformers and llama.cpp converter versions. Add desktop training control and stronger evaluation before general release. Test larger personal databases and crash recovery. Current budget is an admission estimate, not a filesystem quota.
5. Profile simultaneous voice, inference and retrieval under memory pressure. Test optional GPU bindings, Quality and trusted imported GGUFs, accelerated and low-resource paths, battery behavior, and native ARM. Improve VAD and noise suppression, automatic interruption, and offline neural voice support.
6. Add a multilingual accuracy corpus and regression tests for ungrounded assumptions, repeated questions, and prompt quality across all templates. Active update checking and full system-wide focus restoration remain deferred.

## Windows distribution on E

The two local 0.1.5 builds remain unchanged. The separate Colab preview uses a per-user GPU session for prompt generation. See [connection and notebook instructions](docs/COLAB.md). Run `python -m scripts.colab_bundle` and place the generated notebook beside the newly built executable to expose the Colab controls. Include current QML files. No Google OAuth registration or live GPU validation is included.
