import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "../components"
ColumnLayout{
    id:models
    spacing:12
    RowLayout{
        T{text:"Model library";font.weight:Font.DemiBold;font.pixelSize:18;Layout.fillWidth:true}
        T{text:win.s.free+" free";color:win.muted;font.pixelSize:12}
        ActionButton{text:"Import GGUF";symbol:"plus";onClicked:win.act("custom")}
    }
    ListView{
        id:catalog
        Layout.fillWidth:true;Layout.fillHeight:true;clip:true;model:win.s.models
        delegate:ColumnLayout{
            id:row
            required property int index
            required property var modelData
            property bool running:win.s.downloading===modelData.key
            property bool speech:["Base","Small"].includes(modelData.key)
            property bool memory:modelData.key==="Memory"
            width:ListView.view.width;spacing:0
            Section{visible:[0,3,5].includes(row.index);text:row.memory?"Semantic memory":row.speech?"Speech recognition":"Prompt generation";Layout.topMargin:row.index===0?0:16}
            Rule{}
            RowLayout{
                Layout.preferredHeight:72;Layout.fillWidth:true;spacing:12
                Glyph{name:row.memory?"person":row.speech?"mic":"models";tint:row.modelData.ready?win.violet:win.muted;Layout.leftMargin:4}
                ColumnLayout{
                    Layout.fillWidth:true;spacing:4
                    RowLayout{
                        T{text:row.modelData.key;font.weight:Font.DemiBold}
                        T{visible:row.modelData.active;text:"Selected";color:win.violet;font.pixelSize:12}
                    }
                    T{text:row.modelData.name;Layout.fillWidth:true;color:win.muted;font.pixelSize:12}
                }
                ColumnLayout{
                    Layout.preferredWidth:106
                    T{text:row.modelData.size;font.pixelSize:13}
                    T{text:"~"+row.modelData.ram+" RAM";font.pixelSize:12;color:win.muted}
                }
                ActionButton{text:"Use";visible:row.modelData.ready&&!row.modelData.active&&!row.memory;onClicked:api.setting(row.speech?"speech":"model",row.modelData.key)}
                ActionButton{symbol:"trash";hint:"Remove model";flatLook:true;visible:row.modelData.ready;enabled:!win.s.downloading&&!win.s.busy;onClicked:win.confirm("Remove "+row.modelData.key+" from this device?","remove",row.modelData.key)}
                ActionButton{
                    Layout.preferredWidth:120;symbol:row.running?"stop":row.modelData.ready?"check":"download"
                    text:row.running?"Pause "+win.s.progress+"%":row.modelData.ready?"Verify":"Download"
                    primary:row.modelData.active&&!row.modelData.ready
                    enabled:!win.s.downloading||row.running
                    onClicked:win.act(row.running?"pause":"download",row.modelData.key)
                }
            }
            Rectangle{visible:row.running;height:2;width:parent.width*win.s.progress/100;color:win.accent}
        }
        ScrollBar.vertical:ScrollBar{}
    }
    T{visible:!!win.cfg.custom;text:"Custom GGUF   "+win.cfg.custom;Layout.fillWidth:true}
    Rule{}
    T{text:"Files are verified after download. Memory estimates vary by context size.";color:win.muted;font.pixelSize:12}
}
