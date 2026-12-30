import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "../components"
ColumnLayout{
    id:history
    property string thread:""
    property bool filtered:!!query.text||filter.currentIndex>0||starred.selected
    function search(){win.act("filter",[query.text,filter.currentIndex?filter.currentText:"",starred.selected,thread])}
    Component.onCompleted:Qt.callLater(search)
    Connections{target:api;function onHistoryChanged(){history.search()}}
    spacing:16
    RowLayout{
        Field{id:query;placeholderText:"Search prompts";Layout.fillWidth:true;onTextEdited:history.search()}
        Choice{id:filter;model:["All categories",...Object.keys(win.s.templates)];onActivated:history.search()}
        ActionButton{id:starred;symbol:"star";text:"Favourites";onClicked:{selected=!selected;history.search()}}
        ActionButton{symbol:"trash";flatLook:true;hint:"Clear history";enabled:win.s.personal.total>0;onClicked:win.confirm("Delete all prompts and versions?","delete","")}
    }
    ActionButton{text:"All prompts";symbol:"undo";visible:!!thread;onClicked:{thread="";history.search()}}
    Rule{}
    Item{
        Layout.fillHeight:true;Layout.fillWidth:true
        ColumnLayout{
            anchors.centerIn:parent;visible:!win.s.rows.length;spacing:12
            Glyph{name:"history";tint:win.violet;Layout.alignment:Qt.AlignHCenter;icon.width:32;icon.height:32;Layout.preferredWidth:40;Layout.preferredHeight:40}
            T{Layout.alignment:Qt.AlignHCenter;text:history.filtered?"No matches":"No prompts yet";font.pixelSize:18;font.weight:Font.DemiBold}
            T{text:history.filtered?"Try another search or category.":win.cfg.history?"Your saved prompts and their versions will appear here.":"Saving is off in Settings.";color:win.muted;Layout.alignment:Qt.AlignHCenter}
            ActionButton{Layout.alignment:Qt.AlignHCenter;Layout.topMargin:8;symbol:"plus";text:"New prompt";onClicked:{win.act("reset");win.page=0}}
        }
        ListView{
            anchors.fill:parent;model:win.s.rows;clip:true
            delegate:ColumnLayout{
                id:item
                required property var modelData
                width:ListView.view.width;spacing:8
                RowLayout{
                    T{text:item.modelData.title;Layout.fillWidth:true;font.weight:Font.DemiBold;font.pixelSize:15}
                    T{text:item.modelData.created;color:win.muted;font.pixelSize:12}
                }
                T{text:item.modelData.summary.replace(/\s+/g," ");Layout.fillWidth:true;color:win.muted}
                RowLayout{
                    T{text:item.modelData.category+"  /  "+item.modelData.platform;color:win.muted;Layout.fillWidth:true;font.pixelSize:12}
                    ActionButton{symbol:"star";hint:"Toggle favourite";selected:!!item.modelData.favourite;flatLook:true;onClicked:{win.act("star",item.modelData.thread);history.search()}}
                    ActionButton{text:"Versions";flatLook:true;visible:!history.thread;onClicked:{history.thread=item.modelData.thread;history.search()}}
                    ActionButton{symbol:"trash";hint:"Delete";flatLook:true;onClicked:win.confirm("Delete this prompt and its versions?","delete",item.modelData.thread)}
                    ActionButton{text:"Open";onClicked:win.act("open",item.modelData.id)}
                }
                Rule{Layout.bottomMargin:16}
            }
        }
    }
}
