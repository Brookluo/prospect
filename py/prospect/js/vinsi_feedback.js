// A standalone Bokeh page has no server. Keep drafts per target and exact report.
if (!customElements.get("vinsi-feedback")) {
    class VinsiFeedback extends HTMLElement {
        static pickers = new Map()
        static drafts = new Map()
        static inspector = ""

        connectedCallback() {
            if (this.initialized) return
            const form = this.querySelector("form")
            if (!form) return
            this.initialized = true
            const meta = JSON.parse(form.dataset.meta)
            const prefix = "prospect:vinsi-feedback:v1:" + meta.targetid + ":" + meta.report_sha256 + ":"
            const download = form.querySelector("[data-export]")
            const status = form.querySelector('[role="status"]')
            const inspector = form.elements.namedItem("inspector")
            const controls = [...form.elements].filter(el => el.name && el !== inspector)
            const sections = [...form.querySelectorAll("details")]
            let key, draft
            const updateProgress = () => {
                download.disabled = !controls.some(el => el.value.trim())
                for (const section of sections) {
                    const reviewed = [...section.querySelectorAll("[name]")].some(el => el.value.trim())
                    section.querySelector(".review-state").textContent = reviewed ? "Reviewed" : ""
                }
            }
            const loadDraft = () => {
                key = prefix + inspector.value.trim().toUpperCase()
                draft = VinsiFeedback.drafts.get(key)
                let message = "Drafts stay in this browser."
                if (!draft) {
                    try {
                        draft = JSON.parse(localStorage.getItem(key))
                    } catch {
                        message = "Browser storage unavailable. Download to keep your review."
                    }
                }
                for (const el of controls) el.value = draft?.values?.[el.name] || ""
                updateProgress()
                status.textContent = download.disabled ? message : "Draft restored for this target."
            }
            // Remember the active inspector for navigation and reload in this tab.
            const inspectorKey = "prospect:vinsi-feedback:inspector"
            try {
                VinsiFeedback.inspector = sessionStorage.getItem(inspectorKey) || VinsiFeedback.inspector
            } catch { /* In-memory switching still works when browser storage is blocked. */ }
            inspector.value = VinsiFeedback.inspector
            loadDraft()
            inspector.addEventListener("change", () => {
                inspector.value = inspector.value.trim().toUpperCase()
                VinsiFeedback.inspector = inspector.value
                try { sessionStorage.setItem(inspectorKey, inspector.value) } catch {}
                loadDraft()
            })
            form.addEventListener("input", event => {
                if (event.target === inspector) return
                const values = Object.fromEntries(controls.map(el => [el.name, el.value]))
                draft = {values, updated_at: new Date().toISOString()}
                VinsiFeedback.drafts.set(key, draft)
                updateProgress()
                try {
                    localStorage.setItem(key, JSON.stringify(draft))
                    status.textContent = "Draft saved in this browser."
                } catch {
                    status.textContent = "Draft held on this page. Download before closing."
                }
            })
            form.addEventListener("submit", event => event.preventDefault())
            form.addEventListener("click", event => {
                const locate = event.target.closest("[data-locate]")
                if (locate) VinsiFeedback.pickers.get(this.dataset.picker).value = locate.dataset.locate
            })
            download.addEventListener("click", () => {
                const invalid = form.querySelector(":invalid")
                if (invalid) {
                    invalid.closest("details").open = true
                    invalid.reportValidity()
                    return
                }
                const value = name => form.elements.namedItem(name)?.value.trim() || null
                const review = {
                    ...meta, inspector: value("inspector"), updated_at: draft.updated_at,
                    features: meta.features.map(f => ({
                        ...f, assessment: value("feature_" + f.rank), note: value("feature_" + f.rank + "_note"),
                    })),
                    reasoning: form.elements.namedItem("reasoning") ?
                        {assessment: value("reasoning"), note: value("reasoning_note")} : null,
                    final_answer: form.elements.namedItem("classification") ?
                        {classification: value("classification"), redshift: value("redshift"),
                         suggested_class: value("suggested_class"),
                         suggested_redshift: value("suggested_z") === null ? null : Number(value("suggested_z")),
                         note: value("answer_note")} : null,
                    missed_evidence: value("missed_evidence"),
                }
                const blob = new Blob([JSON.stringify(review, null, 2) + "\n"], {type: "application/json"})
                const link = document.createElement("a")
                link.href = URL.createObjectURL(blob)
                const initials = (review.inspector || "anonymous").replace(/[^a-zA-Z0-9_-]/g, "_")
                link.download = "vinsi-feedback-" + meta.targetid + "-" + initials + ".json"
                link.click()
                setTimeout(() => URL.revokeObjectURL(link.href), 1000)
                status.textContent = "Feedback exported for target " + meta.targetid + "."
            })
        }
    }
    customElements.define("vinsi-feedback", VinsiFeedback)
}
customElements.get("vinsi-feedback").pickers.set(picker.id, picker)
