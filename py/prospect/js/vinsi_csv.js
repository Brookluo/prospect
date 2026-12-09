// Each input spectrum contributes at most one row, including feedback-only reviews.
const answerFields = ["reasoning", "reasoning_note", "classification", "redshift", "suggested_class",
                      "suggested_z", "answer_note", "missed_evidence"]
const featureFields = ["measurement_id", "center_A", "feature_type", "selection", "assessment", "note"]
const columns = ["VINSI_spectrum_id", "VINSI_report_sha256", "VINSI_inspector", "VINSI_updated_at",
                 "VINSI_interpretation_status", ...answerFields.map(field => "VINSI_" + field)]
for (let rank = 1; rank <= 3; rank++) {
    columns.push(...featureFields.map(field => "VINSI_feature_" + rank + "_" + field))
}
const initials = scanner.value.trim().toUpperCase()
const rows = []
for (const meta of review_meta) {
    const draft = meta && readVinsiDraft(vinsiDraftKey(meta, initials))
    if (draft?.invalid) {
        window.alert("Check the " + draft.invalid + " field for " + (meta.spectrum_id || meta.targetid) +
                     " before downloading the CSV.")
        return
    }
    if (!draft || !Object.values(draft.values).some(value => value.trim())) {
        rows.push(null)
        continue
    }
    const values = draft.values
    const row = {VINSI_spectrum_id: meta.spectrum_id, VINSI_report_sha256: meta.report_sha256,
                 VINSI_inspector: initials, VINSI_updated_at: draft.updated_at,
                 VINSI_interpretation_status: meta.interpretation_status}
    for (const name of answerFields) row["VINSI_" + name] = values[name]
    for (const feature of meta.features) {
        const key = "feature_" + feature.rank
        const prefix = "VINSI_" + key + "_"
        for (const field of featureFields) row[prefix + field] = feature[field]
        row[prefix + "assessment"] = values[key]
        row[prefix + "note"] = values[key + "_note"]
    }
    rows.push(row)
}
download_vi_file(output_file_fields, cds_metadata.data, vi_filename_input.value, {columns, rows})
