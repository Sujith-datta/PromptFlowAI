# Hardware compatibility

The 0.1.5 Windows x64 voice replay used CPU inference. Low available memory can select Lite despite a Balanced preference. Check the active model in System when comparing response quality.

0.1.3 received one verified paste in an offline Edge contenteditable control. Actual ChatGPT environments differ in the Windows accessibility metadata they expose. Unsupported targets use manual copy. A memory check during packaging initially rejected Lite. The updated estimate uses 2 GiB for Lite at 4,096 tokens based on measured peak RSS near 1.9 GiB, plus the existing system reserve.

Version 0.1.1 verified an inactive 48 kHz mono WASAPI stream on the selected Intel microphone array. The previous 16 kHz stream failed with PortAudio -9997. The new conversion path was exercised with synthetic 48 kHz speech in dictation and prompt modes, without capturing live microphone audio.

Only one Windows x64 machine was exercised. Windows reported build 26300, Intel Core Ultra 7 155H, 15.5 GiB visible memory, Intel Arc graphics and Intel AI Boost. The DXGI query returned 128 MiB dedicated and 9,056 MiB shared graphics memory. These values are OS reports and do not measure memory available for AI offload.

| Component | Measured on this host | Other configurations |
| --- | --- | --- |
| llama.cpp | CPU AVX2, 6 threads, Lite and Balanced | Quality, custom GGUF, Apple Silicon, other ARM and non-AVX2 hosts untested |
| Speech | CPU int8, English synthetic speech with Base and Small | Real microphones, natural pauses, noise, regional accents, Telugu, Hindi and mixed speech require validation |
| Voice | Windows SAPI voice enumeration and file synthesis | Physical speaker output, neural add-ons and non-Windows voices untested |
| Retrieval | Quantized multilingual E5 on ONNX Runtime CPU | Quality requires a representative evaluation set |
| Insertion | Windows EDIT message and single undo in an isolated fixture | Real host discovery, browser composers, VS Code and other editors unverified |
| Packaging | Windows x64 PyInstaller folder and unsigned Inno Setup executable | macOS DMG and Linux deb jobs defined, neither run |

The Intel GPU and NPU were detected. The installed inference binding is CPU-only. No CUDA, ROCm, Vulkan, Metal, Intel OpenVINO or NPU acceleration was tested or distributed in this build. Alternative llama.cpp bindings must support the model and backend. Automatic selection can time local CPU and GPU warm-up probes if the installed binding supports offload. This branch needs hardware testing.

Target 16 GB RAM and 8 GB free space for the default setup. The two default downloads total approximately 2.98 GB. The optional embedding model adds about 135 MB. Lite and Base together add about 1.27 GB. Installing all profiles, including Quality and the complete personal data allowance, exceeds 8 GB. Training and original full-precision checkpoints require considerably more. The 7 GiB target is advisory, with conservative load checks, smaller-model fallback, context adjustment and idle unloading. Low available memory prevented even Lite from loading while a separate test process remained resident. The app surfaced an error rather than attempting an unsafe allocation.
