import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id:dialog
    objectName:"colabBox"
    anchors.centerIn:Overlay.overlay
    modal:true
    width:496
    padding:24
    background:Box{}
    contentItem:ColumnLayout{
        spacing:16
        RowLayout{
            T{text:"Google Colab";font.pixelSize:19;font.weight:Font.DemiBold;Layout.fillWidth:true}
            ActionButton{flatLook:true;symbol:"close";hint:"Close";onClicked:dialog.close()}
        }
        T{Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.violet
            text:win.s.colabGPU?"Connected   /   "+win.s.colabGPU+"   /   Qwen3 4B":win.s.privateMode?"Private session · Local only":win.s.busy?win.s.status:"On device"}
        T{visible:!win.s.colabGPU;Layout.fillWidth:true;wrapMode:Text.Wrap
          text:"Open Colab with your Google account. Start one empty GPU notebook and keep it connected. GPU time depends on your account and may use compute units."}
        T{Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted
          text:"While connected, new prompts, edits and voice transcripts go to your Google runtime. Audio and personal memory stay on this device. Disconnect to return to local processing."}
        Rule{}
        T{Layout.fillWidth:true;wrapMode:Text.Wrap;visible:!win.s.colabGPU
          text:win.s.colabClient?"Sign in with the same Google account to load Qwen on your GPU.":"For app sign-in, choose a Google Desktop OAuth client JSON. Without one, upload PromptFlow GPU.ipynb in Colab and work there directly."}
        T{Layout.fillWidth:true;wrapMode:Text.Wrap;color:win.muted;visible:!!win.s.colabGPU;text:"Disconnect closes the app session. End your GPU runtime in Colab when finished."}
        RowLayout{
            ActionButton{text:"Open Colab";onClicked:win.act("colab","open");enabled:!win.s.busy}
            ActionButton{text:"Show files";visible:!win.s.colabGPU;onClicked:win.act("colab","folder");enabled:!win.s.busy}
            Item{Layout.fillWidth:true}
            ActionButton{primary:true;text:win.s.colabGPU?"Disconnect":win.s.colabClient?"Sign in with Google":"Choose client…"
                enabled:!win.s.busy&&!win.s.privateMode
                onClicked:{dialog.close();win.act("colab",win.s.colabGPU?"disconnect":"connect")}}
        }
    }
}
