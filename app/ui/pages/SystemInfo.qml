import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
ColumnLayout{
    spacing:16
    RowLayout{
        T{text:"Device and performance";font.pixelSize:18;font.weight:Font.DemiBold;Layout.fillWidth:true}
        ActionButton{text:"Unload models";enabled:!win.s.busy;onClicked:win.act("unload")}
    }
    ListView{
        id:list
        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;spacing:0
        property var values:Object.assign({"App memory":win.s.ram,"Available RAM":win.s.available},win.s.info,win.s.metrics)
        model:Object.keys(values)
        delegate:Item{
            required property string modelData
            width:ListView.view.width;height:Math.max(44,detail.implicitHeight+24)
            Rule{width:parent.width}
            RowLayout{
                anchors.fill:parent;anchors.margins:8
                T{text:modelData;Layout.preferredWidth:184;color:win.muted;font.pixelSize:13}
                T{id:detail;text:list.values[modelData]||"Unavailable";wrapMode:Text.Wrap;Layout.fillWidth:true;font.pixelSize:13}
            }
        }
        footer:Section{width:list.width;visible:!Object.keys(win.s.metrics).length;text:"Run a prompt to see model speed and latency."}
        ScrollBar.vertical:ScrollBar{}
    }
    T{text:"PromptFlow AI   /   0.1.5";color:win.dim;font.pixelSize:12}
}
