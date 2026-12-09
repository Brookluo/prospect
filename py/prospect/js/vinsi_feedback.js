{
    let Feedback = customElements.get("vinsi-feedback")
    if (!Feedback) {
        Feedback = class VinsiFeedback extends HTMLElement {
            static bindings = new Map()
            static drafts = new Map()

            connectedCallback() {
                const form = this.querySelector("form")
                const binding = VinsiFeedback.bindings.get(this.dataset.picker)
                if (!form || !binding || this.detachScanner) return
                const meta = JSON.parse(form.dataset.meta)
                const controls = [...form.elements].filter(el => el.name)
                const sections = [...form.querySelectorAll("details")]
                const status = form.querySelector('[role="status"]')
                const initials = () => binding.scanner?.value.trim().toUpperCase() || ""
                let key
                const updateProgress = () => {
                    for (const section of sections) {
                        const filled = [...section.querySelectorAll("[name]")].some(el => el.value.trim())
                        section.querySelector(".review-state").textContent = filled ? "Reviewed" : ""
                    }
                }
                const load = () => {
                    key = vinsiDraftKey(meta, initials())
                    const draft = readVinsiDraft(key)
                    for (const el of controls) el.value = draft?.values?.[el.name] || ""
                    updateProgress()
                    status.textContent = "Feedback for " + (initials() || "anonymous") + " · " +
                        (controls.some(el => el.value.trim()) ? "Draft restored." : "Drafts stay in this browser.")
                }
                const signal = binding.scanner?.properties.value.change
                signal?.connect(load)
                this.detachScanner = () => signal?.disconnect(load)
                load()
                form.oninput = () => {
                    const values = Object.fromEntries(controls.map(el => [el.name, el.value]))
                    const draft = {values, updated_at: new Date().toISOString(),
                                   invalid: controls.find(el => !el.validity.valid)?.name}
                    VinsiFeedback.drafts.set(key, draft)
                    updateProgress()
                    try {
                        localStorage.setItem(key, JSON.stringify(draft))
                        status.textContent = "Draft saved for " + (initials() || "anonymous") + "."
                    } catch {
                        status.textContent = "Draft held on this page. Download the CSV before closing."
                    }
                }
                form.onsubmit = event => event.preventDefault()
                form.onclick = event => {
                    const locate = event.target.closest("[data-locate]")
                    if (locate) binding.picker.value = locate.dataset.locate
                }
            }

            disconnectedCallback() {
                this.detachScanner?.()
                this.detachScanner = null
            }
        }
        Feedback.bindings.set(picker.id, {picker, scanner})
        customElements.define("vinsi-feedback", Feedback)
    } else {
        Feedback.bindings.set(picker.id, {picker, scanner})
    }
}
