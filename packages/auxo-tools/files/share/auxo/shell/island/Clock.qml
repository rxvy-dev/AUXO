import QtQuick
import Quickshell
import qs
import qs.components

// "21:47  Sat 28"
Row {
    property bool showDate: true
    property int size: Theme.text + 1
    spacing: 8
    SystemClock { id: clock; precision: Config.showSeconds ? SystemClock.Seconds : SystemClock.Minutes }
    PText {
        text: Qt.formatDateTime(clock.date, Config.twelveHour ? (Config.showSeconds ? "h:mm:ss ap" : "h:mm ap")
                                                                : (Config.showSeconds ? "HH:mm:ss" : "HH:mm"))
        font.pixelSize: parent.size; color: Theme.fg
    }
    PText { visible: parent.showDate; text: Qt.formatDateTime(clock.date, "ddd d"); font.pixelSize: parent.size - 2; color: Theme.muted }
}
