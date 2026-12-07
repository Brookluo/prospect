// Feature coordinates are measured in the observed frame. Only the zoom range
// and the VINSI annotations belong to this panel; VI and main ranges are independent.
const report = reports[slider.value]
const rows = report.features
const key = report.key
if (cb_obj === slider) {
    selected.labels = key.map(i => rows[i].label)
    selected.visible = key.length > 0
    picker.options = [["", "Follow pointer"], ...rows.map((f, i) => [String(i), f.label])]
    picker.visible = rows.length > 0
    picker.value = rows.length ? String(key[0] ?? 0) : ""
    conclusion.text = report.summary
    if (feedback) feedback.text = feedback_template.replace("{form}", () => report.feedback ?? no_feedback)
} else if (cb_obj === selected && selected.active != null && key[selected.active] != null) {
    picker.value = String(key[selected.active])
}

const index = picker.value === "" ? -1 : Number(picker.value)
const feature = rows[index]
const keyIndex = key.indexOf(index)
selected.active = keyIndex < 0 ? null : keyIndex
detail.text = feature ? feature.evidence : ""
detail.visible = Boolean(feature)
marker.visible = tag.visible = zoom_mark.visible = Boolean(feature)
band.visible = Boolean(feature && feature.width > 0)
if (feature) {
    const scale = frame.active === 1 ? 1 / (1 + Number(redshift.value)) : 1
    if (!(Number.isFinite(scale) && scale > 0)) return
    const x = feature.center * scale
    marker.location = tag.x = zoom_mark.location = x
    tag.text = feature.id
    if (band.visible) {
        const halfWidth = feature.width * scale / 2
        band.left = x - halfWidth
        band.right = x + halfWidth
    }
    zoom.start = x - 100 * scale
    zoom.end = x + 100 * scale
}
