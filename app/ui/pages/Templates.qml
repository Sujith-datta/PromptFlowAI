import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
ColumnLayout{
    id:editor
    property bool platform:false
    property var entries:platform?win.s.platforms:win.s.templates
    property string selected:"Coding"
    function choose(name){selected=name;titleField.text=name;body.text=entries[name]||""}
    Component.onCompleted:choose(selected)
    spacing:16
    RowLayout{
        ActionButton{text:"Categories";selected:!editor.platform;flatLook:true;onClicked:{editor.platform=false;editor.choose("Coding")}}
        ActionButton{text:"AI platforms";selected:editor.platform;flatLook:true;onClicked:{editor.platform=true;editor.choose("ChatGPT")}}
        Item{Layout.fillWidth:true}
        ActionButton{text:"New";symbol:"plus";onClicked:editor.choose("")}
    }
    Rule{}
    RowLayout{
        Layout.fillHeight:true;spacing:24
        ListView{
            Layout.preferredWidth:172;Layout.fillHeight:true;spacing:5;clip:true;model:Object.keys(editor.entries)
            delegate:ActionButton{required property string modelData;width:ListView.view.width;text:modelData;startAligned:true;flatLook:true;selected:editor.selected===modelData;tone:selected?win.violet:win.muted;onClicked:editor.choose(modelData)}
        }
        Rectangle{Layout.fillHeight:true;width:1;color:win.line}
        Item{
            Layout.fillWidth:true;Layout.fillHeight:true
            ColumnLayout{
                anchors.fill:parent;anchors.margins:0;spacing:16
                Section{text:"Profile name"}
                Field{id:titleField;Layout.fillWidth:true;placeholderText:"Profile name"}
                Section{text:"Instructions"}
                ScrollView{
                    Layout.fillWidth:true;Layout.fillHeight:true
                    TextArea{id:body;wrapMode:TextEdit.Wrap;color:win.ink;font.pixelSize:15;selectByMouse:true;textFormat:TextEdit.PlainText;padding:16;background:Box{}}
                }
                RowLayout{
                    ActionButton{text:"Save";primary:true;onClicked:{win.act("profile",[editor.platform?"platforms":"categories",titleField.text,body.text]);editor.selected=titleField.text}}
                    Item{Layout.fillWidth:true}
                    ActionButton{text:"Use profile";enabled:!!editor.entries[editor.selected];onClicked:{api.setting(editor.platform?"platform":"template",editor.selected);win.page=0}}
                }
            }
        }
    }
}
