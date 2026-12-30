import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
ScrollView{
    id:scroll
    property int tab:0
    property var groups:["Voice and conversation","Prompt preferences","Appearance","Performance","Shortcuts","Privacy and startup"]
    contentWidth:availableWidth
    ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
    Component.onCompleted:Qt.callLater(function(){win.act("devices")})
    ColumnLayout{
        width:scroll.availableWidth-12;spacing:5
        RowLayout{
            Layout.fillWidth:true;spacing:4
            Repeater{model:["Voice","Prompts","Appearance","Performance","Shortcuts","Privacy"]
                ActionButton{required property string modelData;required property int index;text:modelData;flatLook:true;selected:index===scroll.tab;onClicked:scroll.tab=index}
            }
        }
        Rule{Layout.topMargin:8;Layout.bottomMargin:8}
        Repeater{
            model:[
             ["Voice and conversation"],["inputMode","Voice mode",["Prompt","Dictation"]],["microphone","Microphone","devices"],["speaker","Speaker","outputs"],["voice","Offline voice","voices"],
             ["language","Speech language",["Auto","English","Hindi","Telugu"]],["volume","Volume",0,100],["speed","Speaking speed",-80,80],["speak","Read questions aloud"],["handsfree","Listen after each question"],["audio","Audio test"],
             ["Prompt preferences"],["followups","Ask follow-up questions"],["platform","Default platform","platforms"],["template","Task category","templates"],["instructions","Custom instructions","text"],["checklist","Enable quality review"],
             ["Appearance"],["theme","Theme",["Dark","Light","System"]],["accent","Accent colour · #RRGGBB","text"],["reduced","Reduce motion"],["top","Keep floating bar on top"],["opacity","Bar opacity",60,100],
             ["Performance"],["model","Language model","profiles"],["speech","Whisper model",["Small","Base"]],["context","Context tokens",[2048,4096,8192,16384]],["backend","Offload preference",["Auto","CPU","GPU"]],["budget","RAM target · GiB",3,64],["threads","Threads · 0 for automatic",0,64],["unload","Unload after idle minutes",1,60],["battery","Battery saver"],["low","Prefer smaller installed models"],
             ["Shortcuts"],["toggle",Qt.platform.os==="linux"?"Toggle voice ball":"Hold to talk","text"],["handsKey","Start or finish hands-free","text"],["generate","Generate now","text"],["copyKey","Copy prompt","text"],["insert","Insert prompt","text"],
             ["Privacy and startup"],["history","Store prompt history locally"],["chatgptInsert","Auto-paste in supported AI message boxes"],["voiceAuto",Qt.platform.os==="osx"?"Insert in TextEdit":"Auto-paste in supported Windows editors"],["startup","Launch at login"]
            ].filter(function(row,i,items){
                if(Qt.platform.os==="osx"&&row[0]==="insert")return false
                if(row[0]==="chatgptInsert"&&Qt.platform.os!=="windows")return false
                let start=items.findIndex(r=>r[0]===scroll.groups[scroll.tab])
                let end=items.findIndex(r=>r[0]===scroll.groups[scroll.tab+1])
                return i>=start&&(end<0||i<end)
            })
            delegate:Rectangle{
                required property var modelData
                property string key:modelData[0]
                property bool heading:modelData.length===1
                property var value:win.cfg[key]
                Layout.fillWidth:true;Layout.preferredHeight:heading?48:48
                color:"transparent"
                Rule{anchors.bottom:parent.bottom;width:parent.width;visible:!heading}
                RowLayout{
                    anchors.fill:parent;anchors.leftMargin:0;anchors.rightMargin:4
                    T{Layout.fillWidth:true;text:heading?key:modelData[1];font.pixelSize:heading?17:14;font.weight:heading?Font.DemiBold:Font.Normal}
                    Loader{
                        Layout.preferredWidth:key==="audio"?310:Math.min(320,scroll.width*.45)
                        sourceComponent:heading?null:key==="audio"?audioRow:modelData.length===2?toggleRow:modelData[2]==="text"?inputRow:modelData.length===4?sliderRow:choiceRow
                        Component{id:toggleRow;Item{implicitHeight:36;Switch{anchors.right:parent.right;anchors.verticalCenter:parent.verticalCenter;checked:!!value;onClicked:api.setting(key,checked)}}}
                        Component{id:choiceRow;Choice{property var pick:modelData[2];model:typeof pick!=="string"?pick:pick==="profiles"?(win.cfg.custom?["Balanced","Lite","Quality","Advanced"]:["Balanced","Lite","Quality"]):["templates","platforms"].includes(pick)?["Auto",...Object.keys(win.s[pick])]:win.s[pick];field:key}}
                        Component{id:inputRow;Field{text:value||"";onEditingFinished:if(text!==value&&!api.setting(key,text))text=value}}
                        Component{id:sliderRow;RowLayout{
                            Slider{Layout.fillWidth:true;from:modelData[2];to:modelData[3];stepSize:1;value:win.cfg[key];onPressedChanged:if(!pressed)api.setting(key,Math.round(value))}
                            T{text:String(value);Layout.preferredWidth:34}
                        }}
                        Component{id:audioRow;RowLayout{
                            ActionButton{text:"Refresh";onClicked:win.act("devices")}
                            ActionButton{text:win.s.busy?"Stop":"Test mic";onClicked:win.act(win.s.busy?"cancel":"test")}
                            ActionButton{text:"Hear voice";onClicked:win.act("sample")}
                        }}
                    }
                }
            }
        }
        ProgressBar{Layout.fillWidth:true;visible:scroll.tab===0&&win.s.status==="Listening";value:win.meter}
        T{visible:scroll.tab===4&&win.s.conflicts.length>0;text:"Unavailable · "+win.s.conflicts.map(k=>win.cfg[k]).join(", ")+(Qt.platform.os==="osx"?". Check permissions and restart.":". Retrying automatically. You can also remap above.");wrapMode:Text.Wrap;Layout.fillWidth:true;color:win.recording}
        T{visible:scroll.tab===4;wrapMode:Text.Wrap;Layout.fillWidth:true;text:Qt.platform.os==="osx"?"Allow Input Monitoring for shortcuts and Accessibility for TextEdit in System Settings → Privacy & Security. Restart after granting access. Hold to speak and release to finish.":"Hold to speak. Release to insert. Double-tap for hands-free. Esc cancels.";color:win.muted}
        T{visible:scroll.tab===5;text:"Windows protects prompt text with your account. Other systems use local files. Use a private session for sensitive tasks.";wrapMode:Text.Wrap;Layout.fillWidth:true;color:win.muted;Layout.topMargin:12}
        ActionButton{visible:scroll.tab===5;Layout.topMargin:12;text:"Delete all local data";tone:"#ea7987";enabled:!win.s.busy&&!win.s.downloading;onClicked:win.confirm("Delete all prompts, downloaded models and settings?","wipe","")}
    }
}
