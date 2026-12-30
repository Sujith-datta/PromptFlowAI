PromptFlow AI | Google Colab preview for Windows x64

Choose one mode at a time. Each person uses their own Google account and GPU quota. No local GPU is required. Availability, time limits and compute charges depend on Google. This accelerates prompt writing only. Speech recognition still needs the local Whisper model. No model training is performed.

USE THE NOTEBOOK WITHOUT APP REGISTRATION
1. Sign in at https://colab.research.google.com and select File > Upload notebook.
2. Select PromptFlow GPU.ipynb from this folder. Choose Runtime > Change runtime type and select an available GPU.
3. Run the cells in order. The initial download is about 8 GB on Colab. Repeat the last cell to create additional prompts. Copy the result manually.
4. Clear notebook outputs before sharing. Disconnect and delete the runtime when finished.

CONNECT THE DESKTOP APP (preview)
1. Close any other PromptFlow instance, including its tray icon. Keep this folder together. Launch PromptFlowAI.exe and open Colab in the top bar.
2. Start one dedicated, empty GPU runtime using the same Google account. Keep it connected. If Transformers or Accelerate is missing, run only the first setup cell in the supplied notebook before connecting.
3. Start a fresh prompt outside private mode. Select Connect. If requested, select your trusted Google Desktop OAuth client JSON. Sign in in your browser and check the requested access. Wait for the GPU name.
4. Use text or voice in prompt mode. New requests, platform instructions, transcripts and edits are sent to Google during the connection. Audio and preference memory stay local. Avoid sensitive text. Local history settings still apply.
5. Disconnect in PromptFlow and end the runtime in Colab. Sign in again if access expires. Closing the app cannot guarantee remote cleanup after network failure. If access or GPU quota is unavailable, use local mode with downloaded models.

FOR THE PUBLISHER
This build contains no registered Google client. For direct sign-in, register a Desktop app OAuth client in a Google Cloud project with Colab API and MCP access. Configure the consent screen, scope https://www.googleapis.com/auth/colaboratory and test users. Complete any required Google verification before public release. Supply the installed application configuration as google-desktop.json beside the executable or select it at connection time. Never distribute access tokens, account credentials, web client secrets or service account keys. The app uses browser sign-in, loopback callback and PKCE. Access tokens remain in process memory. School policies may restrict access.
Test the full connection on a permitted account before distribution. A signed-in browser alone does not authorize the desktop app.

https://developers.google.com/colab/api/reference/mcp
https://developers.google.com/identity/protocols/oauth2/native-app
https://research.google.com/colaboratory/faq.html
https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507
