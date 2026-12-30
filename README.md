# PromptFlow AI

**Speak your idea. Get the perfect prompt.**

**Mac preview** · [Intel and Apple Silicon setup](docs/MACOS.md) · [Check build status](https://github.com/Sujith-datta/PromptFlowAI/actions/workflows/macos.yml)

Choose a Windows x64 preview from [Releases](https://github.com/Sujith-datta/PromptFlowAI/releases).

| Download | Getting started |
| --- | --- |
| [Installer](https://github.com/Sujith-datta/PromptFlowAI/releases/download/v0.1.5/PromptFlowAI-0.1.5-win-x64-Setup.exe) | Run Setup for Start menu access and an uninstaller. |
| [Portable](https://github.com/Sujith-datta/PromptFlowAI/releases/download/v0.1.5/PromptFlowAI-0.1.5-win-x64-Portable.zip) | Extract the full ZIP and launch PromptFlowAI.exe. |
| [Google Colab](https://github.com/Sujith-datta/PromptFlowAI/releases/download/v0.1.5/PromptFlowAI-0.1.5-win-x64-Colab.zip) | Use the [notebook](<docs/PromptFlow GPU.ipynb>) or configure [desktop sign-in](docs/COLAB.md). |

The installer and portable app process text and speech locally after model setup. The experimental Colab edition sends prompt text and voice transcripts to your own Google runtime when connected. Desktop sign-in needs a Google OAuth desktop client configuration. Live GPU access is unverified and depends on account quota.

![PromptFlow AI home](docs/screenshots/home.png)

These Windows previews are unsigned. See [test results](TEST_RESULTS.md) and [release gates](docs/RELEASE.md).

## Use the app

**Version 0.1.5** expands short ideas in Prompt mode. You can speak the whole request once. For most short briefs the result includes an objective, specific instructions and a deliverable. Ask for a short prompt to keep it compact. Dictation still transcribes your words directly. Check the result before sending, especially names, numbers and implied requirements.

**Version 0.1.4** shows the floating microphone at launch after setup. Click once to start hands-free input and click the stop icon to finish. The waveform follows your microphone level. The X or Escape cancels. You can also hold Ctrl + Alt + Space and release to finish, or double-tap the shortcut within half a second to start hands-free. Use Ctrl + Alt + D to toggle hands-free. A second click within half a second of starting cancels an accidental recording.

The result goes directly into the original verified text box without a confirmation dialog. Keep the field and caret unchanged during processing. The voice ball returns to idle after a brief checkmark. Right-click the ball to paste the last draft into a newly focused supported field. An unverified target keeps the draft in PromptFlow. The standard Windows microphone permission still applies.

Settings → Shortcuts lists registration conflicts. Windows retries are automatic every four seconds. If a different program keeps the shortcut, change the binding or use the ball. Automatic placement is enabled by default in supported Windows native editors and supported AI composers. These controls are separate in Settings → Privacy. Claude and Gemini support depends on the accessibility information exposed by their web editors and is unverified.

**Version 0.1.3 generates immediately.** Speak or type your complete instructions. PromptFlow rewrites them as a ready-to-paste prompt without interviewing you. The optional guided workflow is under Settings → Prompts → Ask follow-up questions.

### Draft in ChatGPT on Windows

1. Leave PromptFlow running. Click the ChatGPT message box on chatgpt.com with no text selected.
2. Hold Ctrl + Alt + Space while speaking. Release to finish. You can also click the voice ball to start and stop.
3. Leave the same tab, field and caret in place. PromptFlow checks the destination again before pasting once. Review the draft and send it yourself.

This is enabled separately under Settings → Privacy → Paste into the focused ChatGPT message box. The app looks for a supported HTTPS document and its focused editable prompt-textarea using Windows UI Automation. The browser or desktop app may not expose this information. Keep the draft in PromptFlow and use Ctrl + Alt + C to copy if automatic placement is unavailable. No message is sent automatically. Drafts entered in ChatGPT are subject to ChatGPT's own data handling even before submission.

ChatGPT placement temporarily uses the Windows clipboard. The app attempts to restore transferable formats after pasting and leaves newer clipboard content alone. If clipboard contents cannot be preserved, the user switches focus, or verification fails, check the editor before pasting manually. Avoid using this with sensitive clipboard data.

Version 0.1.2 adds interview recovery. If the model cannot format a clarification, PromptFlow can still draft from your original words for manual review. When a generation attempt fails, you can edit your last input, retry it or select Generate now. Pending text is local and temporary.

Version 0.1.1 supports microphones with native sample rates other than 16 kHz. Keep the preferred input selected. Use Settings → Voice → Test mic to check the level meter. The app converts the selected device's audio on this computer.

Run the installer under `dist` or open `dist/PromptFlowAI/PromptFlowAI.exe` with its adjacent files intact. Follow the welcome walkthrough. Already installed models are detected. For a new machine, install Balanced and Small in Models. Lite and Base reduce memory requirements. The optional Memory download powers semantic retrieval. The manager contacts Hugging Face only when asked to install, resume or repair a file. Network access is unnecessary after verified setup. Imported GGUF files are referenced in place. Use trusted models.

Choose an AI destination or keep Any AI. Type an idea and press Enter, or activate the mic. Shift+Enter inserts a newline. Click in the preview to edit. Moving focus saves a version if history is on. Refine includes translation, length, variation, checklist, read-aloud and export. For an existing prompt, paste in the initial composer and use the sparkle action. Template and destination rules are editable in Templates.

### Windows voice controls

| Shortcut | Action |
| --- | --- |
| Ctrl + Alt + Space | Hold to speak, release to finish. Taps below 160 ms are ignored. |
| Ctrl + Alt + D | Start or finish hands-free capture |
| Ctrl + Alt + Enter | Generate from current conversation |
| Ctrl + Alt + C | Copy the completed draft |
| Ctrl + Alt + V | Attempt one verified insertion |
| Escape | Cancel active work |
| Ctrl + M | Workspace mic |
| Ctrl + B | Collapse the sidebar |
| Ctrl + N | New draft |
| Ctrl + 1 through 4 | New prompt, History, Templates, My AI |
| Ctrl + , | Settings |

The tray menu opens the dashboard or toggles the floating voice ball. Drag it to reposition. Right-click for controls. The ball has a 32 logical pixel face and a 52 pixel hit area. Settings → Voice switches between Prompt and Dictation. Speech feedback uses installed OS voices. The mic stays closed during synthesis. To interrupt, use the mic or Escape. Continuous spoken interruption detection is not implemented. A first cold capture may take longer to prepare. Dashboard recording ends on natural silence. Hold and hands-free sessions tolerate longer pauses, with a silence timeout and a duration cap.

Native text editor insertion is a separate setting for supported Notepad and WordPad multiline editors. This uses EM_REPLACESEL without changing the clipboard. For other web forms, VS Code, Cursor, and unverified controls, use Copy and paste manually.

## My AI

Use Remember to save a preference. Use Feedback → Remember interaction to approve a concise summary for retrieval. Install Memory first. Positive ratings can promote an indexed example and negative ones exclude it. After three distinct positively reviewed edits with consistent length changes the app suggests a disabled preference. Enable it explicitly to use it. The confidence indication is a heuristic. Copying never rates a prompt. Feedback → Approve for training separately saves the current example for optional training.

The shared personal budget defaults to 2,000 MB. Category targets are soft allocations. The manager reserves space before saving records. Base models are excluded. History expiry is applied on launch and spares starred items. JSON export is readable and contains sensitive content. Protect exports. Import recreates history, imports disabled notes and does not transfer training consent or vectors. Re-save imported interaction notes to index them. Forget Everything resets personalization. Settings → Privacy can clear history, settings, training artifacts and downloaded model files together.

Private sessions skip history, personalization lookup and learning, and discard active drafts on switching. The app never saves raw microphone audio. Windows uses account-scoped DPAPI for conversation content, memory text, embeddings, custom instructions, feedback details and examples. Metadata, template overrides, adapter files and exports remain readable. Other operating systems use local user permissions. Use disk encryption and avoid secrets. Filtering for automatic memory is heuristic and cannot detect every sensitive value.

## Development on Windows

From the project root with Python 3.11, create an isolated environment and install the pinned lockfile.

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python -m pip install -r requirements-windows.lock --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu --only-binary llama-cpp-python
.venv\Scripts\python -m app.main
.venv\Scripts\python -m pytest -q
.venv\Scripts\python packaging/build.py
ISCC packaging/windows.iss
```

The existing workspace has a populated .venv. The portable Windows executable and installer require no Python installation. The app uses the OS user-data directory, normally %LOCALAPPDATA%\PromptFlowAI. The procedure for other build hosts is in [.github/workflows/package.yml](.github/workflows/package.yml).

See [architecture](ARCHITECTURE.md), [design](docs/DESIGN.md), [optional training](docs/TRAINING.md), [compatibility](HARDWARE_COMPATIBILITY.md), [progress](DEVELOPMENT_STATUS.md) and [release notes](CHANGELOG.md).

## Windows distribution on E

The two local 0.1.5 builds remain unchanged. The separate Colab preview uses a per-user GPU session for prompt generation. See [connection and notebook instructions](docs/COLAB.md). Run `python -m scripts.colab_bundle` and place the generated notebook beside the newly built executable to expose the Colab controls. Include current QML files. No Google OAuth registration or live GPU validation is included.
