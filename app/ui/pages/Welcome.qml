import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
Item {
    property var titles:["Welcome to PromptFlow AI","Your device","Choose your setup","Storage check","Install local models","Test your microphone","Choose a voice","Global shortcut","Try a prompt","You're ready"]
    property var notes:["Speak your idea. Get the perfect prompt.","Hardware detection runs locally.","Recommended from available memory. Change it anytime.","Models stay on your computer. Hardware acceleration is optional.","Download each model you want. You can pause and resume later.","Test opens your microphone for five seconds. Audio is never saved.","Select an installed offline voice and an input language.",Qt.platform.os==="osx"?"Allow Input Monitoring for shortcuts. Hold to speak and release to finish.":"Hold to talk on Windows. Release to finish recording.","Try the example or enter an idea. Requires an installed language model.","Return to Models anytime to manage your offline setup."]
    property var lm:win.s.models.find(m=>m.key===win.cfg.model)
    property var stt:win.s.models.find(m=>m.key===win.cfg.speech)
    function finish(bar){win.step=0;api.setting("onboarded",true);if(bar)win.act("show")}
    ColumnLayout {
        anchors.centerIn:parent;width:Math.min(parent.width-80,720);spacing:19
        RowLayout{
            Layout.alignment:Qt.AlignHCenter;spacing:10;Layout.bottomMargin:24
            Image{source:"../../../assets/logo/mark.svg";sourceSize.width:32;sourceSize.height:32}
            T{text:"PromptFlow AI";font.pixelSize:18;font.weight:Font.DemiBold}
        }
        T{text:win.step===0?"Speak your idea. Get the perfect prompt.":titles[win.step];font.pixelSize:24;font.weight:Font.DemiBold;Layout.alignment:Qt.AlignHCenter;font.letterSpacing:-.5}
        T{text:win.step===0?(win.s.colabEdition?"Go to dashboard to connect Google Colab. Install Whisper for voice input.":"A voice and text workspace that runs on your device."):notes[win.step];font.pixelSize:15;color:win.muted;Layout.fillWidth:true;wrapMode:Text.Wrap;horizontalAlignment:Text.AlignHCenter}
        Item{
            visible:win.step===0;Layout.fillWidth:true;Layout.preferredHeight:168
            Wave{width:parent.width*.87;height:116;anchors.centerIn:parent;gap:136}
            ActionButton{symbol:"widget";primary:false;text:"Voice ball";hint:"Open the floating assistant";onClicked:win.act("toggle");anchors.centerIn:parent;implicitHeight:40}
        }
        Box{
            visible:win.step>0
            Layout.fillWidth:true;Layout.preferredHeight:225
            ColumnLayout{
                anchors.fill:parent;anchors.margins:24;spacing:12
                Item{Layout.fillHeight:true}
                Repeater{
                    model:win.step===1?["Processor","Architecture","GPU","RAM"]:[] 
                    T{required property string modelData;Layout.fillWidth:true;text:modelData+"    "+(win.s.info[modelData]||"Detecting…")}
                }
                T{visible:win.step===2;text:win.s.recommend+" recommended   ·   "+win.s.available+" available"}
                RowLayout{visible:win.step===2
                    Choice{model:["Balanced","Lite","Quality"];field:"model"}
                    Choice{model:["Small","Base"];field:"speech"}
                }
                T{visible:win.step===3;text:"Language model    "+(lm?lm.size:"Local GGUF")+"       Speech    "+stt.size+"       Free    "+win.s.free}
                Repeater{
                    model:win.step===4?[lm,stt].filter(m=>!!m):[]
                    RowLayout{
                        required property var modelData
                        T{Layout.fillWidth:true;text:modelData.name+"  ·  "+modelData.size}
                        ActionButton{primary:!modelData.ready;enabled:!modelData.ready&&(!win.s.downloading||win.s.downloading===modelData.key);text:modelData.ready?"Installed":win.s.downloading===modelData.key?"Pause "+win.s.progress+"%":"Download";onClicked:win.act(win.s.downloading?"pause":"download",modelData.key)}
                    }
                }
                Choice{visible:win.step===5;Layout.fillWidth:true;field:"microphone";model:win.s.devices}
                RowLayout{visible:win.step===5
                    ActionButton{text:win.s.busy?"Stop":"Allow & test";onClicked:win.act(win.s.busy?"cancel":"test")}
                    ProgressBar{Layout.fillWidth:true;value:win.meter}
                }
                RowLayout{visible:win.step===6
                    Choice{Layout.fillWidth:true;model:win.s.voices;field:"voice"}
                    Choice{model:["Auto","English","Hindi","Telugu"];field:"language"}
                    ActionButton{text:"Preview";onClicked:win.act("sample")}
                }
                Field{visible:win.step===7;Layout.fillWidth:true;text:win.cfg.toggle;onEditingFinished:api.setting("toggle",text)}
                T{visible:win.step===8;Layout.fillWidth:true;wrapMode:Text.Wrap;maximumLineCount:3;text:win.s.error||win.s.question||win.s.prompt||win.s.status}
                RowLayout{visible:win.step===8
                    Field{id:demo;Layout.fillWidth:true;text:"I want to make an AI receptionist."}
                    ActionButton{text:win.s.busy?"Cancel":"Generate";onClicked:{win.act(win.s.busy?"cancel":"turn",demo.text);demo.clear()}}
                }
                T{visible:win.step===9;text:"No account required. You control local history in Settings."}
                Item{Layout.fillHeight:true}
            }
        }
        RowLayout{
            Layout.alignment:Qt.AlignHCenter;spacing:12;Layout.topMargin:13
            ActionButton{visible:win.step>0;text:"Back";onClicked:win.step--}
            ActionButton{text:win.step===9?"Launch floating assistant":win.step===0?"Get started":"Continue";primary:true;onClicked:{
                if(win.step===9)finish(true)
                else{win.step++;if(win.step===5)win.act("devices")}
            }}
            ActionButton{text:"Go to dashboard";flatLook:true;tone:win.muted;onClicked:finish(false)}
        }
        Row{Layout.alignment:Qt.AlignHCenter;spacing:6
            Repeater{model:10;Rectangle{required property int index;width:win.step===index?20:6;height:6;radius:3;color:win.step===index?win.accent:win.line}}
        }
    }
}
