pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Notifications

// The notification server (replaces mako): history, Do Not Disturb and the "show this now" queue.
Singleton {
    id: root
    property bool dnd: false
    readonly property var list: server.trackedNotifications.values
    readonly property int count: list.length
    signal arrived(var n)

    NotificationServer {
        id: server
        keepOnReload: true
        bodySupported: true
        bodyMarkupSupported: false
        actionsSupported: true
        imageSupported: true
        persistenceSupported: true
        onNotification: n => {
            n.tracked = true
            if (!root.dnd || n.urgency === NotificationUrgency.Critical) root.arrived(n)
        }
    }
    function clear() { for (const n of list.slice()) n.dismiss() }
}
