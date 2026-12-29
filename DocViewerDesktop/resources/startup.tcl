# Comente a linha abaixo ou use 0 para ocultar a barra e manter as mensagens.
set show_progress_bar 1

set canvas .root.canvas
$canvas create text 30 148 -anchor w -fill #dce5ef -font {Arial -15} -tags status
$canvas create rectangle 30 175 490 181 -fill #364455 -outline {} -state hidden -tags track
$canvas create rectangle 30 175 30 181 -fill #67baff -outline {} -state hidden -tags progress
$canvas create text 490 148 -anchor e -fill #a9d5ff -font {Arial -15 bold} -state hidden -tags percent

proc docviewer_status {args} {
    global canvas status_text show_progress_bar
    if {[regexp {^DV_STAGE:([0-9]+):(.*)$} $status_text -> percent message]} {
        $canvas itemconfigure status -text $message
        if {[info exists show_progress_bar] && $show_progress_bar} {
            $canvas itemconfigure track -state normal
            $canvas coords progress 30 175 [expr {30 + 460 * $percent / 100.0}] 181
            $canvas itemconfigure progress -state normal
            $canvas itemconfigure percent -state normal -text "$percent%"
        }
    } else {
        $canvas itemconfigure status -text "Extraindo: [file tail $status_text]"
    }
}
trace add variable status_text write docviewer_status
$canvas itemconfigure status -text "Preparando bibliotecas..."
