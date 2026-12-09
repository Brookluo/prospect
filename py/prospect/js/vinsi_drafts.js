// Use the same key as earlier VINSI pages so an inspector can recover old drafts.
function vinsiDraftKey(meta, initials) {
    return "prospect:vinsi-feedback:v1:" + meta.targetid + ":" + meta.report_sha256 + ":" + initials.trim().toUpperCase()
}

function readVinsiDraft(key) {
    const held = customElements.get("vinsi-feedback")?.drafts.get(key)
    try {
        const saved = JSON.parse(localStorage.getItem(key))
        // A more recent edit may have come from another tab.
        if (saved && (!held || saved.updated_at > held.updated_at)) return saved
    } catch { /* Keep working with the in-page copy if browser storage is unavailable. */ }
    return held
}
