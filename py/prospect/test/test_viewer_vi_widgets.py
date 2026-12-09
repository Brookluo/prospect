# Licensed under a 3-clause BSD style license - see LICENSE.rst
# -*- coding: utf-8 -*-
"""Test prospect.viewer.vi_widgets.
"""
import csv
import io
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from ..viewer.vi_widgets import ViewerVIWidgets


class TestViewerVIWidgets(unittest.TestCase):
    """Test prospect.viewer.vi_widgets.
    """

    @classmethod
    def setUpClass(cls):
        pass

    @classmethod
    def tearDownClass(cls):
        pass

    def setUp(self):
        pass

    def tearDown(self):
        pass

    def test_imports(self):
        """Force pytest to recognize this file as a test module, and
        therefore import the objects above.
        """
        self.assertTrue(issubclass(ViewerVIWidgets, object))

    @unittest.skipUnless(shutil.which("node"), "Node.js required to execute the standalone CSV callback")
    def test_feedback_export_selects_only_current_inspector_and_report(self):
        """A cleared draft, another inspector, or an old report must not create a VI row."""
        targets = [str(39633452638670352 + i) for i in range(5)]
        reports = [dict(targetid=t, report_sha256="current", features=[]) for t in targets]
        data = dict(TARGETID=targets, VI_quality_flag=["-1"] * 5, VI_issue_flag=[""] * 5,
                    VI_comment=[""] * 5, VI_z=["", "", "", "", "1.02"])
        note = 'Quoted "line", Å\nsecond line'
        drafts = {}
        for i, digest, initials, text in [(0, "current", "AB", note), (1, "old", "AB", note),
                                         (2, "current", "CD", note), (3, "current", "AB", "")]:
            drafts[f"prospect:vinsi-feedback:v1:{targets[i]}:{digest}:{initials}"] = json.dumps(
                dict(values={"missed_evidence": text}, updated_at="2026-01-01T00:00:00Z"))
        js = Path(__file__).resolve().parents[1] / "js"
        setup = """
            const config = JSON.parse(require("node:fs").readFileSync(0, "utf8"))
            const {review_meta, drafts, data} = config
            const customElements = {get: () => undefined}
            const localStorage = {getItem: key => drafts[key] || null}
            const scanner = {value: "ab"}, cds_metadata = {data}, vi_filename_input = {value: "test.csv"}
            const output_file_fields = [["TARGETID", "TARGETID"], ["VI_z", "VI_z"]]
            const window = {Blob: class {constructor(parts) {this.csv = parts[0]}}}
            const saveAs = blob => process.stdout.write(blob.csv)
        """
        source = "\n".join((setup, (js / "save_vi.js").read_text(), (js / "vinsi_drafts.js").read_text(),
                             "(function() {", (js / "vinsi_csv.js").read_text(), "})()"))
        run = subprocess.run(["node", "-e", source], text=True, capture_output=True, check=True,
                             input=json.dumps(dict(review_meta=reports, drafts=drafts, data=data)))
        rows = list(csv.DictReader(io.StringIO(run.stdout)))
        self.assertEqual([r["TARGETID"] for r in rows], [targets[0], targets[4]])
        self.assertEqual(rows[0]["VINSI_missed_evidence"], note)
        self.assertEqual(rows[0]["VINSI_inspector"], "AB")
        self.assertEqual(rows[1]["VI_z"], "1.02")
        self.assertEqual(rows[1]["VINSI_missed_evidence"], "")
