import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"

ColumnLayout {
    id:home
    property bool editing:!!(win.s.prompt||win.s.draft)
    property bool fresh:!editing&&!win.s.chat.length&&!win.s.retryText
    property string retryText:win.s.retryText
    onRetryTextChanged:if(retryText&&idea)idea.text=retryText
    property bool shortPage:height<610
    property var starters:[
        ["code","Build an app","I want to build an AI receptionist for a dental clinic."],
        ["image","Generate an image","Create an editorial photograph of a city just before sunrise."],
        ["pen","Write a proposal","Help me write a concise project proposal for my team."]]
    spacing:12
    Connections {
        target:api
        function onClearText(){idea.clear();win.seed=""}
    }
    Connections {target:win;function onSeedChanged(){idea.text=win.seed;idea.forceActiveFocus()}}
    Item{visible:home.fresh;Layout.fillHeight:true;Layout.maximumHeight:48}
    ColumnLayout{
        visible:home.fresh;Layout.alignment:Qt.AlignHCenter;spacing:home.shortPage?8:16
        Item{
            Layout.alignment:Qt.AlignHCenter;Layout.preferredWidth:Math.min(home.width,560);Layout.preferredHeight:home.shortPage?84:104
            Wave{anchors.centerIn:parent;width:parent.width;height:88;gap:96}
            Mic{anchors.centerIn:parent}
        }
        T{
            text:win.s.status==="Idle"?"Speak your idea":win.s.status==="Error"?"Try again":win.s.status
            Layout.alignment:Qt.AlignHCenter;font.pixelSize:24;font.weight:Font.DemiBold;font.letterSpacing:-.6
        }
        RowLayout{
            Layout.alignment:Qt.AlignHCenter;spacing:6;Layout.topMargin:-4
            T{text:win.s.busy?"Press":"Click the microphone or press";color:win.muted;font.pixelSize:13}
            Key{label:win.s.busy?"Esc":"Ctrl + M"}
            T{text:win.s.busy?"to cancel":"to start";color:win.muted;font.pixelSize:13}
        }
    }
    Item{visible:home.fresh;Layout.fillHeight:true;Layout.maximumHeight:24}
    RowLayout{
        visible:!home.fresh; Layout.fillWidth:true;spacing:12
        T{text:win.s.status;color:win.violet;font.bold:true}
        T{text:win.s.retryText?"Your idea is still here":win.s.target+"  /  "+win.s.category;color:win.muted;Layout.fillWidth:true}
        ActionButton{text:"Undo";visible:win.s.hasUndo;onClicked:win.act("undo")}
        ActionButton{text:"New";symbol:"plus";onClicked:win.act("reset")}
    }
    T {visible:!!win.s.error;Layout.fillWidth:true;text:win.s.error;wrapMode:Text.Wrap;color:win.dark?"#ff9a91":"#9f2c25"}
    T {visible:win.s.reviewRequired&&!win.s.busy;Layout.fillWidth:true;text:"Drafted from your words. Review the details before inserting.";wrapMode:Text.Wrap;color:win.muted}
    ListView{
        visible:!home.fresh&&!home.editing;Layout.fillWidth:true;Layout.fillHeight:true;spacing:9;clip:true
        model:win.s.chat
        onCountChanged:Qt.callLater(positionViewAtEnd)
        delegate:Box{
            required property var modelData
            width:ListView.view.width;height:lineText.implicitHeight+34
            color:modelData.role==="assistant"?Qt.alpha(win.accent,.14):win.surface
            T{id:lineText;anchors.centerIn:parent;width:parent.width-36;text:modelData.content;wrapMode:Text.Wrap;font.pixelSize:16}
        }
    }
    Box{
        visible:home.editing;Layout.fillWidth:true;Layout.fillHeight:true
        ScrollView{
            anchors.fill:parent;anchors.margins:13;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
            TextArea{
                id:preview;property string saved:win.s.draft||win.s.prompt
                text:saved;readOnly:win.s.busy;selectByMouse:true
                color:win.ink;font.pixelSize:15;wrapMode:TextEdit.Wrap;textFormat:TextEdit.PlainText
                onEditingFinished:if(!win.s.busy&&text!==win.s.prompt)win.act("edit",text)
            }
        }
    }
    ScrollView{
        visible:!!win.s.analysis;Layout.fillWidth:true;Layout.preferredHeight:94
        TextArea{readOnly:true;wrapMode:TextEdit.Wrap;text:win.s.analysis;color:win.muted;textFormat:TextEdit.PlainText}
    }
    RowLayout{
        visible:home.editing&&!win.s.busy;Layout.fillWidth:true
        ActionButton{text:"Regenerate";onClicked:win.act("generate")}
        ActionButton{text:"Feedback";visible:!win.s.privateMode&&win.cfg.history;onClicked:ratings.open()
            Menu{
                id:ratings
                MenuItem{text:"Excellent";onTriggered:win.act("rate",2)}
                MenuItem{text:"Good";onTriggered:win.act("rate",1)}
                MenuItem{text:"Needs improvement";onTriggered:win.act("rate",-1)}
                MenuItem{text:"Incorrect";onTriggered:win.act("rate",-2)}
                MenuSeparator{}
                MenuItem{text:"Remember interaction";onTriggered:win.confirm("Index confirmed details for local retrieval?","remember","")}
                MenuItem{text:"Approve for training";onTriggered:win.confirm("Save this conversation and draft for local training?","approve","")}
            }
        }
        ActionButton{text:"Refine";onClicked:refine.open()
            Menu{
                id:refine
                MenuItem{text:"Shorten";onTriggered:win.act("shorten")}
                MenuItem{text:"Expand";onTriggered:win.act("expand")}
                MenuItem{text:"New variation";onTriggered:win.act("variation")}
                MenuItem{text:"Quality checklist";enabled:win.cfg.checklist;onTriggered:win.act("review")}
                MenuItem{text:"Translate…";onTriggered:translation.open()}
                MenuItem{text:"Read aloud";onTriggered:win.act("read")}
                MenuItem{text:"Export text";onTriggered:win.act("export")}
            }
            Dialog{
                id:translation;title:"Translate into";modal:true;parent:Overlay.overlay;anchors.centerIn:parent
                standardButtons:Dialog.Ok|Dialog.Cancel
                Field{id:language;placeholderText:"Language";width:210}
                onAccepted:if(language.text.trim())win.act("translate",language.text.trim())
            }
        }
        Item{Layout.fillWidth:true}
        ActionButton{text:"Copy";symbol:"copy";onClicked:win.act("copy")}
        ActionButton{text:"Insert";primary:true;onClicked:win.act("insert")}
    }
    RowLayout{
        visible:(!!win.s.question||!!win.s.retryText)&&!win.s.busy;Layout.fillWidth:true
        ActionButton{visible:!!win.s.question;text:"Skip";onClicked:win.act("skip")}
        ActionButton{visible:!!win.s.question;text:"Choose for me";onClicked:win.act("choose")}
        Item{Layout.fillWidth:true}
        ActionButton{text:"Generate now";primary:true;onClicked:win.act("generate",idea.text)}
    }
    Box{
        id:composer
        Layout.fillWidth:true;Layout.preferredHeight:home.fresh&&!home.shortPage?160:128
        radius:14;border.color:idea.activeFocus?win.violet:win.line
        ColumnLayout{
            anchors.fill:parent;anchors.margins:16;spacing:8
            ScrollView{
                Layout.fillWidth:true;Layout.fillHeight:true;ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
                TextArea{
                    id:idea;objectName:"idea";text:home.retryText||win.seed
                    placeholderText:win.s.live||(home.editing?"Describe an edit…":win.s.question?"Your answer…":"Type your idea, or paste a prompt to improve…")
                    color:win.ink;placeholderTextColor:win.dim;selectByMouse:true;font.pixelSize:16;wrapMode:TextEdit.Wrap;textFormat:TextEdit.PlainText
                    Keys.onReturnPressed:function(event){if(event.modifiers&Qt.ShiftModifier)event.accepted=false;else if(text.trim())win.act("turn",text)}
                }
            }
            RowLayout{
                spacing:8
                Choice{field:"platform";model:["Auto",...Object.keys(win.s.platforms)];Layout.preferredWidth:144;displayText:currentIndex===0?(win.cfg.followups?"Auto platform":"Any AI"):currentText}
                Choice{field:"template";model:["Auto",...Object.keys(win.s.templates)];Layout.preferredWidth:148;displayText:currentIndex===0?"Auto format":currentText}
                ActionButton{visible:home.fresh&&idea.text.length>0;symbol:"spark";hint:"Improve pasted prompt";flatLook:true;onClicked:win.act("improve",idea.text)}
                Item{Layout.fillWidth:true}
                ActionButton{visible:!home.fresh;symbol:win.s.busy||win.s.status==="Speaking"?"stop":"mic";hint:"Voice input";onClicked:win.act(win.s.status==="Listening"?"finish":win.s.busy||win.s.status==="Speaking"?"cancel":"mic")}
                ActionButton{symbol:"arrow";text:home.retryText?"Retry":home.editing?"Apply edit":win.cfg.followups?"Continue":"Generate";hint:"Generate with Enter";enabled:!!idea.text.trim()&&!win.s.busy;primary:enabled;onClicked:win.act("turn",idea.text)}
            }
        }
    }
    RowLayout{
        visible:home.fresh;spacing:6
        Glyph{name:"models";tint:win.dim}
        T{text:win.s.colabGPU?"Qwen3 4B":win.cfg.model==="Advanced"?"Custom GGUF":win.cfg.model==="Balanced"?"Qwen3 4B":win.cfg.model==="Lite"?"Qwen2.5 1.5B":"Qwen2.5 7B";font.pixelSize:12;color:win.muted}
        T{text:"·   "+(win.s.colabGPU||win.cfg.model);color:win.dim;font.pixelSize:12}
        Item{Layout.fillWidth:true}
        Glyph{name:"lock";tint:win.dim}
        T{text:win.s.privateMode?"Private session":win.s.colabGPU?"Google Colab":"Processed locally";font.pixelSize:12;color:win.muted}
    }
    Item{visible:home.fresh;Layout.fillHeight:true;Layout.maximumHeight:32}
    ColumnLayout{
        visible:home.fresh;Layout.fillWidth:true;spacing:0
        RowLayout{
            Layout.fillWidth:true
            Section{text:win.s.recent.length?"Recent prompts":"Quick starts";Layout.leftMargin:8}
            ActionButton{flatLook:true;text:win.s.recent.length?"View history":"All templates";onClicked:win.page=win.s.recent.length?1:3}
        }
        Rule{Layout.topMargin:4;Layout.bottomMargin:4}
        Repeater{
            model:win.s.recent.length?win.s.recent:home.starters
            delegate:ListAction{
                required property var modelData
                required property int index
                property bool recent:!!win.s.recent.length
                Layout.preferredHeight:home.shortPage?38:48
                symbol:recent?"clock":modelData[0]
                symbolColor:recent?win.muted:[win.blue,win.violet,win.dark?"#e2b181":"#945118"][index]
                text:recent?modelData.title:modelData[1]
                meta:recent?modelData.platform:["Coding","Image","Writing"][index]
                onClicked:if(recent)win.act("open",modelData.id);else win.start(modelData[2])
            }
        }
    }
    Item{visible:home.fresh;Layout.fillHeight:true;Layout.maximumHeight:48}
}
