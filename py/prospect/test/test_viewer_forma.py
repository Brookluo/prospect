"""Check target matching and scientific evidence in the standalone VINSI panel."""

import hashlib
from html.parser import HTMLParser
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bokeh.models import RadioGroup, Range1d, Select, Slider, Span
from bokeh.plotting import figure

from ..viewer.forma import forma_panel, load_vinsi_reports


class FeedbackFields(HTMLParser):
    def __init__(self, markup):
        super().__init__()
        self.fields = set()
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'form':
            self.meta = json.loads(attrs['data-meta'])
        if 'name' in attrs:
            self.fields.add(attrs['name'])


class TestVinsiReports(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.target = '39633324649481631'
        self.obs = 'cwt-0123456789abcdef'
        self.other = 'cwt-fedcba9876543210'
        self.report = dict(schema_version=1, wavelength_frame='observed', wavelength_unit='Angstrom',
                           targetid=self.target, interpretation={'status': 'pending'},
                           observations=[dict(measurement_id=self.obs, center_A=6566.4, feature_type='absorption'),
                                         dict(measurement_id=self.other, center_A=5579.2, feature_type='absorption')])

    def write(self, folder, report):
        path = self.root / folder / 'vi_report.json'
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(report), encoding='utf-8')
        return path

    def test_groups_shared_evidence_and_preserves_wavelength_order(self):
        claims = [dict(measurement_id=self.obs, hypothesis=h, candidate_class=c, candidate_redshift=0.0,
                       line='Hα_abs', status='MARGINAL', audit='KEEP') for h, c in [('H2', 'GALAXY'), ('H3', 'STAR')]]
        self.report['interpretation'] = dict(
            status='available', assessment=dict(type='Unknown', redshift=None), line_candidates=claims,
            reasoning=[dict(source='Audit', text=f'Unidentified trough ({self.other}).')])
        path = self.write('source', self.report)
        path.with_name('final_report.md').write_text('<b>review</b>', encoding='utf-8')
        entry = load_vinsi_reports(path)[self.target]
        self.assertEqual(entry['key'], [1, 0])
        self.assertEqual([f['id'] for f in entry['features']], ['F1', 'F2'])
        self.assertIn('Unidentified trough (F1)', entry['features'][0]['evidence'])
        self.assertIn('2 hypotheses cite this same observation', entry['features'][1]['evidence'])
        self.assertIn('VINSI conclusion', entry['summary'])
        self.assertIn('deferred', entry['summary'])
        self.assertIn('&lt;b&gt;review&lt;/b&gt;', entry['summary'])

    def test_exact_target_matching_and_duplicate_detection(self):
        self.write('one', self.report)
        self.write('two', dict(self.report, targetid=int(self.target)+1))
        self.write('blind', dict(self.report, targetid=None))
        self.assertEqual(set(load_vinsi_reports(self.root)), {self.target, str(int(self.target)+1)})
        self.write('duplicate', self.report)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            load_vinsi_reports(self.root)

    def test_unfinished_analysis_never_displays_an_old_conclusion(self):
        for status in ('no_features', 'unavailable', 'pending'):
            with self.subTest(status=status):
                path = self.write('source', dict(self.report, interpretation={'status': status}, observations=[]))
                path.with_name('final_report.md').write_text('Old decision', encoding='utf-8')
                entry = load_vinsi_reports(path.parent)[self.target]
                self.assertEqual(entry['features'], [])
                self.assertNotIn('Old decision', entry['summary'])

    def test_review_follows_citations_then_snr_and_identifies_the_exact_report(self):
        rows = self.report['observations']
        rows += [dict(measurement_id='extra', center_A=8110, feature_type='emission', snr=29),
                 dict(measurement_id='tied', center_A=8115, feature_type='emission', snr=29)]
        rows[1]['snr'] = 2
        self.report['interpretation'] = dict(
            status='available', assessment=dict(type='Unknown', redshift=None), line_candidates=[],
            reasoning=[dict(source='Audit', text=f'The feature {self.obs} is ambiguous. <script>wrong</script>')])
        path = self.write('source', self.report)
        markup = load_vinsi_reports(path)[self.target]['feedback']
        form = FeedbackFields(markup)
        self.assertEqual(form.meta['targetid'], self.target)
        self.assertEqual(form.meta['report_sha256'], hashlib.sha256(path.read_bytes()).hexdigest())
        self.assertEqual([r['measurement_id'] for r in form.meta['features']], [self.obs, 'extra', 'tied'])
        self.assertEqual([r['selection'] for r in form.meta['features']], ['report_citation', 'detector_snr', 'detector_snr'])
        self.assertTrue({'feature_1', 'feature_3', 'reasoning', 'classification', 'redshift',
                         'suggested_z', 'missed_evidence'} <= form.fields)
        self.assertNotIn('feature_4', form.fields)
        self.assertIn('&lt;script&gt;', markup)
        self.assertNotIn('<script>', markup)

    def test_incomplete_report_only_offers_feedback_on_available_items(self):
        for status, observations in [('pending', self.report['observations']), ('no_features', [])]:
            with self.subTest(status=status):
                report = dict(self.report, interpretation={'status': status}, observations=observations)
                form = FeedbackFields(load_vinsi_reports(self.write('source', report))[self.target]['feedback'])
                self.assertEqual(len(form.meta['features']), len(observations))
                self.assertFalse({'reasoning', 'classification', 'redshift', 'feature_3'} & form.fields)
                self.assertIn('missed_evidence', form.fields)
                self.assertEqual('feature_1' in form.fields, bool(observations))

    def test_read_only_viewer_keeps_the_report_without_input_controls(self):
        reports = load_vinsi_reports(self.write('source', self.report))
        plots = SimpleNamespace(fig=figure(), zoomfig=figure(x_range=Range1d(5000, 6000)))
        widgets = SimpleNamespace(ispectrumslider=Slider(start=0, end=1, value=0),
                                  waveframe_buttons=RadioGroup(), z_input=Select())
        panel = forma_panel(reports, [self.target], plots, widgets, Span(), with_vi_widgets=False)
        self.assertIsNotNone(panel.select_one({'name': 'vinsi_conclusion'}))
        self.assertIsNone(panel.select_one({'name': 'vinsi_feedback'}))
