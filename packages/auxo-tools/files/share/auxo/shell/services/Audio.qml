pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Services.Pipewire

// Speaker and microphone volume (PipeWire). `changed` fires when the volume moves, for the OSD.
Singleton {
    id: root
    readonly property var sink: Pipewire.defaultAudioSink
    readonly property var source: Pipewire.defaultAudioSource
    readonly property bool ready: !!(sink && sink.audio)
    readonly property real volume: ready ? sink.audio.volume : 0
    readonly property bool muted: ready ? sink.audio.muted : false
    readonly property real micVolume: source && source.audio ? source.audio.volume : 0
    readonly property bool micMuted: source && source.audio ? source.audio.muted : false
    readonly property string icon: muted || volume <= 0.001 ? "volume-x" : volume < 0.34 ? "volume-1"
                                   : volume < 0.67 ? "volume-2" : "volume-3"
    signal changed()
    property real _last: -1
    onVolumeChanged: { if (_last >= 0 && Math.abs(volume - _last) > 0.004) changed(); _last = volume }
    onMutedChanged: if (_last >= 0) changed()

    PwObjectTracker { objects: [root.sink, root.source] }

    function setVolume(v) { if (ready) { sink.audio.muted = false; sink.audio.volume = Math.max(0, Math.min(1.5, v)) } }
    function toggleMute() { if (ready) sink.audio.muted = !sink.audio.muted }
    function toggleMic() { if (source && source.audio) source.audio.muted = !source.audio.muted }
}
