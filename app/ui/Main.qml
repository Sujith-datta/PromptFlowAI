import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "components"
import "pages"
import "widgets"

ApplicationWindow {
    id:win
    visible:true
    width:Math.min(1140,Screen.desktopAvailableWidth)
    height:Math.min(796,Screen.desktopAvailableHeight)
    minimumWidth:870;minimumHeight:620
    title:s.colabEdition?"PromptFlow AI · Google Colab":"PromptFlow AI"
    font.family:Qt.platform.os==="windows"?"Segoe UI":"Sans Serif"
    property var s:api.state
    property var cfg:s.settings
    property bool dark:cfg.theme==="Dark" || (cfg.theme==="System"&&Qt.styleHints.colorScheme===Qt.Dark)
    property color base:dark?"#151719":"#fbfbfa"
    property color sidebar:dark?"#101214":"#f2f3f3"
    property color surface:dark?"#1D2023":"#ffffff"
    property color raised:dark?"#24272b":"#ffffff"
    property color line:dark?"#32363a":"#dcdfe0"
    property color ink:dark?"#f3f5f6":"#182121"
    property color muted:dark?"#adb3ba":"#505c61"
    property color dim:dark?"#858f98":"#68767b"
    property color accent:cfg.accent==="#73E1BC"&&!dark?"#086b55":cfg.accent
    property color onAccent:accent.r*.299+accent.g*.587+accent.b*.114>.58?"#0b2c22":"#ffffff"
    property color violet:cfg.accent==="#73E1BC"?accent:(dark?Qt.lighter(accent,1.25):Qt.darker(accent,1.2))
    property color blue:dark?"#88bded":"#27608f"
    property color recording:"#ff927d"
    property color hover:dark?"#24272A":"#e9edec"
    property color selected:dark?"#292d30":"#e1e7e5"
    property bool reduce:cfg.reduced
    property bool narrow:width<980||focusMode
    property bool focusMode:false
    property int page:0
    property int step:0
    property string seed:""
    property real meter:0
    property var names:["New prompt","History","Models","Templates","Settings","System","My AI"]
    property var icons:["compose","history","models","templates","settings","system","person"]
    color:base
    palette.window:surface;palette.text:ink;palette.base:raised;palette.button:raised;palette.buttonText:ink;palette.highlight:accent;palette.highlightedText:onAccent;palette.windowText:ink
    Shortcut{sequence:"Ctrl+B";onActivated:win.focusMode=!win.focusMode}
    Shortcut{sequence:"Ctrl+N";onActivated:{win.act("reset");win.page=0}}
    Shortcut{sequence:"Ctrl+,";onActivated:win.page=4}
    Shortcut{sequence:"Ctrl+1";onActivated:win.page=0}
    Shortcut{sequence:"Ctrl+2";onActivated:win.page=1}
    Shortcut{sequence:"Ctrl+3";onActivated:win.page=3}
    Shortcut{sequence:"Ctrl+4";onActivated:win.page=6}
    Shortcut{sequence:"Ctrl+M";onActivated:win.act("mic")}
    function act(k,v){api.action(k,v===undefined?"":v)}
    function go(i){page=i;showNormal();raise();requestActivate()}
    function start(t){seed=t;page=0}
    function confirm(t,k,v){confirmBox.title=t;confirmBox.task=k;confirmBox.arg=v;confirmBox.open()}
    function notify(t){notice.text=t;pill.alert(t);toast.open();dismiss.restart()}
    onClosing:function(event){if(hasTray){event.accepted=false;hide();act("cancel")}else Qt.quit()}
    Shortcut {sequence:"Escape";context:Qt.ApplicationShortcut;onActivated:act("cancel")}
    Connections {
        target:api
        function onPanel(k){if(k==="toggle"&&pill.visible){pill.hide();win.act("cancel")}else pill.appear()}
        function onNavigate(i){win.go(i)}
        function onLevel(v){win.meter=v}
        function onMessage(msg){win.notify(msg)}
    }
    RowLayout {
        anchors.fill:parent;spacing:0;visible:cfg.onboarded
        Rectangle{
            color:win.sidebar
            Layout.fillHeight:true;Layout.preferredWidth:win.narrow?64:216
            ColumnLayout{
                anchors.fill:parent;anchors.leftMargin:12;anchors.rightMargin:12;spacing:4
                RowLayout{
                    Layout.preferredHeight:72;Layout.leftMargin:win.narrow?6:8;spacing:10
                    Image{source:"../../assets/logo/mark.svg";sourceSize.width:28;sourceSize.height:28}
                    T{text:"PromptFlow";visible:!win.narrow;font.pixelSize:17;font.weight:Font.DemiBold;font.letterSpacing:-.5}
                    T{text:"AI";visible:!win.narrow;color:win.violet;font.weight:Font.DemiBold;Layout.leftMargin:-5;font.pixelSize:13}
                }
                Repeater{
                    model:[0,1,3,6]
                    delegate:ActionButton{
                        required property int modelData
                        Layout.fillWidth:true;Layout.preferredHeight:40;flatLook:true
                        text:win.narrow?"":win.names[modelData];symbol:win.icons[modelData]
                        startAligned:!win.narrow;selected:win.page===modelData
                        iconTone:selected?win.violet:win.muted
                        hint:win.names[modelData]+"   Ctrl+"+([0,1,3,6].indexOf(modelData)+1)
                        onClicked:win.page=modelData
                        typeSize:14
                    }
                }
                Rule{Layout.topMargin:12;Layout.bottomMargin:12;Layout.leftMargin:8;Layout.rightMargin:8}
                ActionButton{
                    text:win.narrow?"":win.s.privateMode?"End private session":"Private session"
                    symbol:"lock";startAligned:!win.narrow;hint:"Toggle private session"
                    flatLook:true;selected:win.s.privateMode;Layout.fillWidth:true;Layout.preferredHeight:40
                    onClicked:win.confirm("Switch sessions and clear the current draft?","private","")
                }
                Item{Layout.fillHeight:true}
                Repeater{
                    model:[2,5,4]
                    delegate:ActionButton{
                        required property int modelData
                        Layout.fillWidth:true;Layout.preferredHeight:36;flatLook:true
                        text:win.narrow?"":win.names[modelData];symbol:win.icons[modelData];hint:win.names[modelData]
                        startAligned:!win.narrow;selected:win.page===modelData;onClicked:win.page=modelData
                    }
                }
                Rule{Layout.topMargin:12}
                RowLayout{
                    spacing:8;Layout.preferredHeight:56;Layout.leftMargin:win.narrow?16:12
                    Rectangle{width:7;height:7;radius:4;color:win.violet}
                    T{text:win.s.colabGPU?"Colab · "+win.s.colabGPU:"On device";visible:!win.narrow;font.pixelSize:12;color:win.muted}
                    Item{Layout.fillWidth:true}
                    T{text:win.s.ram;visible:!win.narrow;font.pixelSize:12;color:win.dim;Layout.rightMargin:12}
                }
            }
        }
        Rectangle{Layout.preferredWidth:1;Layout.fillHeight:true;color:win.line}
        ColumnLayout{
            Layout.fillWidth:true;Layout.fillHeight:true;spacing:0
            RowLayout{
                Layout.preferredHeight:56;Layout.fillWidth:true;Layout.leftMargin:16;Layout.rightMargin:24;spacing:8
                ActionButton{symbol:"sidebar";hint:"Toggle sidebar   Ctrl+B";flatLook:true;onClicked:win.focusMode=!win.focusMode}
                T{text:win.page===0&&win.s.prompt?"Prompt editor":win.names[win.page];font.weight:Font.DemiBold;font.pixelSize:14}
                T{text:"Private";visible:win.s.privateMode;color:win.violet;font.pixelSize:12}
                Item{Layout.fillWidth:true}
                ActionButton{objectName:"colabButton";visible:!!win.s.colabEdition;text:win.s.colabGPU?"Colab · "+win.s.colabGPU:"Google Colab";selected:!!win.s.colabGPU;onClicked:colabBox.open()}
                ActionButton{symbol:"widget";flatLook:true;text:"Voice ball";onClicked:win.act("toggle")}
                Key{visible:!win.narrow||!win.s.colabEdition;label:win.s.conflicts.includes("toggle")?"Shortcut unavailable":win.cfg.toggle.replace(/\+/g," + ")}
            }
            Rule{}
            Loader{
                id:pageLoader;Layout.fillHeight:true;Layout.fillWidth:true;Layout.maximumWidth:win.page===0?768:984
                Layout.alignment:Qt.AlignHCenter;Layout.leftMargin:32;Layout.rightMargin:32;Layout.topMargin:24;Layout.bottomMargin:24
                source:cfg.onboarded?"pages/"+["Home","History","Models","Templates","Settings","SystemInfo","Personal"][page]+".qml":""
                onLoaded:if(!win.reduce)fade.restart()
                NumberAnimation{id:fade;target:pageLoader;property:"opacity";from:.3;to:1;duration:140}
            }
        }
    }
    Loader{anchors.fill:parent;active:!cfg.onboarded;source:"pages/Welcome.qml"}
    Pill{id:pill}
    ColabDialog{id:colabBox}
    Popup{
        id:toast;x:(win.width-width)/2;y:win.height-height-26
        closePolicy:Popup.CloseOnPressOutside
        background:Box{color:win.raised}
        contentItem:T{id:notice;wrapMode:Text.Wrap;width:440;horizontalAlignment:Text.AlignHCenter}
        Timer{id:dismiss;interval:4000;onTriggered:toast.close()}
    }
    Dialog{
        id:confirmBox;anchors.centerIn:Overlay.overlay;modal:true;property string task;property string arg
        standardButtons:Dialog.Cancel|Dialog.Ok
        background:Box{}
        onAccepted:win.act(task,arg)
    }
}
