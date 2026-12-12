import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The Mac layout's Launchpad (the first icon in the dock), like macOS's: every app as a big icon
// over the blurred desktop, seven across and five down a page, pages side by side (swipe, scroll
// or the arrow keys) with dots under them, and a small search field at the top. Esc, or a click
// on an empty spot, closes it.
PanelWindow {
    id: win
    visible: Shell.launchpad || stage.opacity > 0
    screen: Quickshell.screens.length ? Quickshell.screens[0] : null
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore          // over the dock and the menu bar too
    WlrLayershell.namespace: "auxo-launchpad"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.launchpad ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    readonly property int cols: 7
    readonly property int rows: 5
    readonly property int perPage: cols * rows
    property string query: ""
    readonly property var shown: {
        const q = query.toLowerCase().trim()
        if (!q) return Apps.all
        return Apps.all.map(a => ({ a: a, s: Apps.score(a, q) })).filter(x => x.s > 10)
                       .sort((x, y) => y.s - x.s).map(x => x.a)
    }
    readonly property var pages: {
        const out = []
        for (let i = 0; i < shown.length; i += perPage) out.push(shown.slice(i, i + perPage))
        return out.length ? out : [[]]
    }

    Connections {
        target: Shell
        function onLaunchpadChanged() {
            if (!Shell.launchpad) return
            field.text = ""; field.forceActiveFocus(); pager.currentIndex = 0; pager.positionViewAtBeginning()
        }
    }
    onQueryChanged: { pager.currentIndex = 0; pager.positionViewAtBeginning() }

    function open(a) { Shell.launchpad = false; Apps.launch(a) }

    // the desktop, dimmed (Hyprland blurs it behind)
    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: Shell.launchpad ? 0.42 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
    }
    MouseArea { anchors.fill: parent; onClicked: Shell.launchpad = false }

    Item {
        id: stage
        anchors.fill: parent
        opacity: Shell.launchpad ? 1 : 0
        scale: Shell.launchpad ? 1 : 1.08                  // it settles in from slightly too big, like the Mac
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        Behavior on scale { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }

        // search
        Rectangle {
            id: searchBox
            anchors { top: parent.top; topMargin: Math.max(40, parent.height * 0.06); horizontalCenter: parent.horizontalCenter }
            width: 260; height: 32; radius: 9
            color: Theme.alpha("#ffffff", 0.2)
            border.width: 1; border.color: Theme.alpha("#ffffff", field.activeFocus ? 0.4 : 0.25)
            Row {
                id: hint
                anchors.centerIn: parent
                visible: !field.text
                spacing: 6
                Icon { name: "search"; size: 14; color: Theme.alpha("#ffffff", 0.85); anchors.verticalCenter: parent.verticalCenter }
                Text { text: "Search"; color: Theme.alpha("#ffffff", 0.85); font { family: Theme.font; pixelSize: 14 }
                       anchors.verticalCenter: parent.verticalCenter }
            }
            TextInput {
                id: field
                anchors { left: parent.left; right: parent.right; leftMargin: 30; rightMargin: 12; verticalCenter: parent.verticalCenter }
                color: "#ffffff"; font { family: Theme.font; pixelSize: 14 }
                selectionColor: Theme.accent; selectedTextColor: Theme.accentFg
                onTextChanged: win.query = text
                Keys.onEscapePressed: { if (text) text = ""; else Shell.launchpad = false }
                Keys.onReturnPressed: if (win.shown.length) win.open(win.shown[0])
                Keys.onEnterPressed: Keys.onReturnPressed(event)
                Keys.onRightPressed: e => { if (!text) pager.incrementCurrentIndex(); else e.accepted = false }
                Keys.onLeftPressed: e => { if (!text) pager.decrementCurrentIndex(); else e.accepted = false }
            }
            Icon { visible: !!field.text; name: "search"; size: 14; color: Theme.alpha("#ffffff", 0.85)
                   anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter } }
            MouseArea { anchors.fill: parent; acceptedButtons: Qt.NoButton }
        }

        // the pages of icons
        ListView {
            id: pager
            anchors { top: searchBox.bottom; topMargin: 30; bottom: dots.top; bottomMargin: 18
                      left: parent.left; right: parent.right }
            orientation: ListView.Horizontal
            snapMode: ListView.SnapOneItem
            highlightRangeMode: ListView.StrictlyEnforceRange
            highlightMoveDuration: Theme.slow
            boundsBehavior: Flickable.StopAtBounds
            interactive: win.pages.length > 1
            clip: true
            model: win.pages
            delegate: Item {
                id: pageItem
                required property var modelData
                width: pager.width; height: pager.height
                readonly property real cellW: Math.min(150, (width - 160) / win.cols)
                readonly property real cellH: Math.min(150, height / win.rows)
                MouseArea { anchors.fill: parent; onClicked: Shell.launchpad = false }   // empty spots close it
                Grid {
                    anchors.centerIn: parent
                    columns: win.cols
                    Repeater {
                        model: pageItem.modelData
                        Item {
                            id: cell
                            required property var modelData
                            width: pageItem.cellW; height: pageItem.cellH
                            readonly property int icon: Math.round(Math.min(width, height) * 0.58)
                            Image {
                                id: ic
                                anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: (parent.height - cell.icon - 26) / 2 }
                                width: cell.icon; height: cell.icon; asynchronous: true
                                sourceSize: Qt.size(cell.icon * 2, cell.icon * 2)
                                source: Quickshell.iconPath(cell.modelData.icon, "application-x-executable")
                                scale: cm.pressed ? 0.88 : 1
                                opacity: cm.pressed ? 0.75 : 1
                                Behavior on scale { NumberAnimation { duration: Theme.fast } }
                            }
                            Text {
                                anchors { top: ic.bottom; topMargin: 8; horizontalCenter: parent.horizontalCenter }
                                width: parent.width - 8; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                                text: cell.modelData.name; color: "#ffffff"
                                font { family: Theme.font; pixelSize: 13; weight: Font.Medium }
                                style: Text.Raised; styleColor: Theme.alpha("#000000", 0.45)
                            }
                            MouseArea { id: cm; anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: win.open(cell.modelData) }
                        }
                    }
                }
                Text {
                    visible: pageItem.modelData.length === 0
                    anchors.centerIn: parent
                    text: "No Results"; color: Theme.alpha("#ffffff", 0.85); font { family: Theme.font; pixelSize: 22 }
                }
            }
            // a scroll of the mouse wheel turns the page
            WheelHandler {
                property real acc: 0
                onWheel: e => {
                    acc += e.angleDelta.y + e.angleDelta.x
                    if (acc <= -120) { pager.incrementCurrentIndex(); acc = 0 }
                    else if (acc >= 120) { pager.decrementCurrentIndex(); acc = 0 }
                }
            }
        }

        // the page dots
        Row {
            id: dots
            anchors { bottom: parent.bottom; bottomMargin: Math.max(40, parent.height * 0.07); horizontalCenter: parent.horizontalCenter }
            spacing: 10
            visible: win.pages.length > 1
            Repeater {
                model: win.pages.length
                Rectangle {
                    required property int index
                    width: 8; height: 8; radius: 4
                    color: Theme.alpha("#ffffff", index === pager.currentIndex ? 0.95 : 0.35)
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                                onClicked: pager.currentIndex = index }
                }
            }
        }
    }
}
