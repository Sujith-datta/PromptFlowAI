# PromptFlow AI for Mac

The [Mac build](https://github.com/Sujith-datta/PromptFlowAI/actions/workflows/macos.yml) runs natively on both processors. Look for a Mac preview under [Releases](https://github.com/Sujith-datta/PromptFlowAI/releases). The workflow publishes a pair only after both disk images pass verification.

## Which download do I need?

In the Apple menu, choose About This Mac. The preview targets macOS 14 and newer with at least 16 GB of memory.

| About This Mac | DMG suffix | Local prompt generation |
| --- | --- | --- |
| Apple M-series chip | arm64 | Metal and CPU, with automatic selection |
| Intel processor | x86_64 | CPU with Accelerate |

Open the matching DMG and drag PromptFlow AI into Applications. Launch it from Applications before enabling Launch at login. The preview has an ad hoc signature. Apple has not notarized it and Gatekeeper may block it. Avoid disabling system security settings.

## First session

1. Download Balanced and Whisper Small in Models for local use. Lite and Whisper Base reduce memory usage. Model files stay under ~/Library/Application Support/PromptFlowAI.
2. In System Settings → Privacy & Security, allow Microphone for voice input and Input Monitoring for global shortcuts. Restart PromptFlow after permission changes. The floating microphone also works without the shortcut.
3. Hold Control + Option + Space while speaking and release to finish. Control + Option + D toggles hands-free capture. Shortcuts can be remapped in Settings.
4. To try insertion, enable Accessibility for PromptFlow, place the cursor in an editable TextEdit document and use the shortcut. Keep the cursor and window unchanged. Insertion never presses Return. For other apps, including browser chat boxes, use Copy and Command + V.
5. The optional Google Colab control opens the bundled notebook folder. Follow the [connection instructions](COLAB.md) starting with a GPU runtime and a Google Desktop OAuth client. While connected, prompt text and transcripts go to Google. Microphone audio stays on the Mac. No live Colab session is part of the build tests.

## Verification

Run the source tests, launch the dashboard offscreen, import the native AI libraries and exercise Silero on silence. The build checks the launcher architecture, verifies the ad hoc signature, starts the packaged app offscreen, and verifies the disk image. Hardware checks still needed include real microphone permissions, hotkey delivery, TextEdit insertion, inference with downloaded weights, GPU speed and login startup. See [release requirements](RELEASE.md) before distribution as a signed product.
