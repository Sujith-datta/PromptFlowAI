import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import "../components"
ScrollView{
    id:scroll
    property var p:win.s.personal
    contentWidth:availableWidth
    ScrollBar.horizontal.policy:ScrollBar.AlwaysOff
    ColumnLayout{
        width:scroll.availableWidth-12;spacing:14
        RowLayout{
            T{text:"Personalization";font.pixelSize:19;font.weight:Font.DemiBold;Layout.fillWidth:true}
            Switch{text:"Use memories";checked:win.cfg.personalization;onClicked:api.setting("personalization",checked)}
        }
        Box{
            Layout.fillWidth:true;Layout.preferredHeight:134
            ColumnLayout{
                anchors.fill:parent;anchors.margins:18
                T{text:scroll.p.storage+"   ·   "+scroll.p.total+" saved conversations   ·   "+scroll.p.feedback+" ratings";Layout.fillWidth:true;font.weight:Font.DemiBold}
                Rectangle{Layout.fillWidth:true;height:6;radius:3;color:win.raised;Rectangle{height:6;width:Math.max(4,parent.width*Math.min(1,scroll.p.ratio));radius:3;color:win.accent}}
                T{text:"Last update   "+scroll.p.updated+"     ·     Approved training examples   "+scroll.p.examples;color:win.muted}
                RowLayout{
                    T{text:"Validated adapter";color:win.muted;font.pixelSize:12}
                    Choice{field:"adapter";model:win.s.adapters;enabled:model.length>1;Layout.preferredWidth:230}
                    T{text:win.s.adapters.length>1?"Balanced only":"No validated adapters";font.pixelSize:12;color:win.muted}
                }
            }
        }
        T{text:"What I remember";font.pixelSize:18;font.weight:Font.DemiBold}
        T{text:"Only approved notes and relevant interactions inform future prompts. Current instructions take priority.";color:win.muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
        RowLayout{
            Choice{id:kind;model:["Technology","Platform","Framework","Writing style","Length","UI design","Output","Experience","Project","Instruction","Interaction"]}
            Field{id:body;property int identity:0;Layout.fillWidth:true;placeholderText:"Add a preference…";maximumLength:600}
            ActionButton{text:body.identity?"Update":"Remember";primary:true;enabled:!!body.text.trim()&&!win.s.busy;onClicked:{win.act("note",[kind.currentText,body.text,body.identity]);body.identity=0;body.clear()}}
        }
        Repeater{
            model:scroll.p.notes
            delegate:Box{
                required property var modelData
                Layout.fillWidth:true;Layout.preferredHeight:Math.max(86,content.implicitHeight+35)
                RowLayout{
                    anchors.fill:parent;anchors.margins:14
                    ColumnLayout{
                        id:content;Layout.fillWidth:true
                        T{text:modelData.kind+"   ·   "+(modelData.confidence===1?"Approved":"Inferred · "+(modelData.confidence>=.8?"high":"medium")+" confidence")+(modelData.score<0?" · excluded by rating":"");color:win.violet;font.pixelSize:12}
                        T{text:modelData.body;Layout.fillWidth:true;wrapMode:Text.Wrap}
                    }
                    Switch{checked:modelData.enabled;onClicked:win.act("toggleNote",modelData.id)}
                    ActionButton{text:"Edit";onClicked:{body.identity=modelData.id;kind.currentIndex=Math.max(0,kind.model.indexOf(modelData.kind));body.text=modelData.body;body.forceActiveFocus()}}
                    ActionButton{text:"Delete";onClicked:win.confirm("Delete this memory?","deleteNote",modelData.id)}
                }
            }
        }
        T{text:"Local storage";font.pixelSize:18;font.weight:Font.DemiBold;Layout.topMargin:10}
        RowLayout{
            T{text:"Budget in MB";Layout.fillWidth:true}
            Choice{model:[500,1000,2000,5000,10000];field:"storage";displayText:model.includes(value)?currentText:"Custom"}
            Field{Layout.preferredWidth:100;text:String(win.cfg.storage);validator:IntValidator{bottom:50;top:1000000} onEditingFinished:if(acceptableInput)api.setting("storage",Number(text))}
        }
        RowLayout{
            T{text:"Keep unstarred history for this many days · 0 keeps all";Layout.fillWidth:true}
            Field{Layout.preferredWidth:100;text:String(win.cfg.retention);validator:IntValidator{bottom:0;top:3650} onEditingFinished:if(acceptableInput&&Number(text)!==win.cfg.retention)win.confirm("Change retention? Expired history is deleted at startup.","retention",text)}
        }
        T{text:"Soft allocations share one limit. Sizes exclude base models and include estimated record bytes.";color:win.muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
        Repeater{
            model:scroll.p.distribution
            RowLayout{
                required property var modelData
                T{text:modelData.name;Layout.fillWidth:true}
                T{text:modelData.usage+"   /   "+modelData.target+" MB";color:win.muted}
            }
        }
        RowLayout{
            ActionButton{text:"Export";onClicked:win.confirm("Export personal data as readable JSON?","backup","")}
            ActionButton{text:"Import";onClicked:win.act("restore")}
            ActionButton{text:"Optimize";onClicked:win.act("optimize")}
        }
        RowLayout{
            ActionButton{text:"Delete datasets and adapters";onClicked:win.confirm("Delete all training data and adapters?","trainingClear","")}
            ActionButton{text:"Forget Everything";tone:"#ed838b";onClicked:win.confirm("Clear memories, feedback, instructions and training data?","forget","")}
        }
        T{text:"Forget Everything keeps prompt history. Settings can delete all local data, including models.";color:win.muted;Layout.fillWidth:true;wrapMode:Text.Wrap}
    }
}

