"""Display VINSI's measured features and final assessment beside a DESI spectrum."""

import hashlib
import json
import math
import re
from collections import defaultdict
from html import escape
from pathlib import Path

from bokeh.layouts import column
from bokeh.models import BoxAnnotation, CustomJS, Div, Label, RadioGroup, Select, Span, Tabs

from ..utilities import get_resources
from .layouts import TabPanel
from .vinsi_feedback import review_form


def load_vinsi_reports(path):
    """Index a single vi_report.json, a target directory, or a VINSI run by TARGETID."""
    path = Path(path)
    if path.is_dir():
        if (path / 'vi_report.json').is_file():
            files = [path / 'vi_report.json']
        else:
            files = sorted(path.glob('*/vi_report.json'))
            if not files:
                raise ValueError(f'No vi_report.json files in {path}')
    else:
        files = [path]
    reports = {}
    for file in files:
        raw = file.read_bytes()
        report = json.loads(raw)
        if (report.get('schema_version'), report.get('wavelength_frame'),
                report.get('wavelength_unit')) != (1, 'observed', 'Angstrom'):
            raise ValueError(f'Unsupported VINSI report schema or wavelength coordinates in {file}')
        target = report.get('targetid')
        if target is None:  # Blinded analysis without a unique DESI target.
            continue
        if type(target) not in (int, str) or not str(target).isdecimal():
            raise ValueError(f'Invalid DESI TARGETID in {file}')
        target = str(target)
        if target in reports:
            raise ValueError(f'Duplicate VINSI reports for TARGETID {target} in {path}')
        final = file.with_name('final_report.md')
        full_text = (final.read_text(encoding='utf-8')
                     if report['interpretation']['status'] == 'available' and final.is_file() else '')
        reports[target] = _panel_data(report, full_text, hashlib.sha256(raw).hexdigest())
    return reports


# Compatibility with callers of the original report loader.
load_forma_reports = load_vinsi_reports


def _display(value):
    if value is None:
        return '—'
    if isinstance(value, float):
        return f'{value:.6g}'
    return escape(str(value))


def _panel_data(report, full_text, digest):
    interpretation = report['interpretation']
    features = sorted(report['observations'], key=lambda f: (f['center_A'], f['measurement_id']))
    labels = {f['measurement_id']: f'F{i}' for i, f in enumerate(features, 1)}
    claims = defaultdict(list)
    for claim in interpretation.get('line_candidates', []):
        claims[claim['measurement_id']].append(claim)
    citations = {}
    reasons = []
    id_pattern = re.compile(r'\bcwt-[0-9a-f]{16}\b')
    for reason in interpretation.get('reasoning', []):
        text = id_pattern.sub(lambda m: labels.get(m[0], m[0]), reason['text'])
        reasons.append(f"<p><b>{_display(reason['source'])}</b> · {escape(text)}</p>")
        for sentence in re.split(r'(?<=[.!?])\s+(?=[A-Z])', reason['text']):
            referenced = [mid for mid in id_pattern.findall(sentence) if mid in labels]
            if referenced:
                excerpt = id_pattern.sub(lambda m: labels.get(m[0], m[0]), sentence)
                for mid in referenced:
                    citations.setdefault(mid, escape(excerpt))

    rows = []
    for f in features:
        mid = f['measurement_id']
        center = f['center_A']
        if not math.isfinite(center) or center <= 0:
            raise ValueError(f'Invalid observed wavelength for {mid}')
        shape = {'emission': 'Peak', 'absorption': 'Trough'}[f['feature_type']]
        width, snr = f.get('fwhm_A'), f.get('snr')
        label = f'{labels[mid]} · {center:.2f} Å · {shape}'
        measurement = []
        if width is not None:
            measurement.append(f'FWHM {width:.2f} Å')
        if snr is not None:
            measurement.append(f'CWT S/N {snr:.1f}')
        evidence = [f'<b>{label}</b>', ' · '.join(measurement)]
        hypotheses = {c['hypothesis'] for c in claims[mid]}
        if claims[mid]:
            evidence.append(f'{len(hypotheses)} hypotheses cite this same observation.'
                            if len(hypotheses) > 1 else 'Candidate line identification')
            for c in claims[mid]:
                evidence.append(f"{_display(c['line'])} · {_display(c['hypothesis'])} "
                                f"{_display(c.get('candidate_class'))}, z = {_display(c.get('candidate_redshift'))}"
                                f" · {_display(c['status'])} / {_display(c['audit'])}")
        elif interpretation['status'] == 'available':
            evidence.append('No reviewed line identification is linked to this feature.')
        if mid in citations and len(hypotheses) < 2:
            evidence.append('<p>' + citations[mid] + '</p>')
        rows.append(dict(id=labels[mid], label=label, center=center, width=width, evidence='<br>'.join(filter(None, evidence))))

    # Shared identifications come first, then other cited observations in wavelength order.
    key = [i for i, f in enumerate(features) if claims[f['measurement_id']] or f['measurement_id'] in citations]
    key.sort(key=lambda i: -len({c['hypothesis'] for c in claims[features[i]['measurement_id']]}))
    status = interpretation['status']
    if status == 'available':
        a = interpretation['assessment']
        z = 'deferred' if a.get('redshift') is None else _display(a['redshift'])
        summary = (f"<b>Class</b> {_display(a.get('type'))} · <b>Redshift</b> {z}<br>"
                   f"Confidence {_display(a.get('confidence'))} · Human review {_display(a.get('human_review'))}")
        if a.get('lines'):
            summary += '<br>Final line identifications: ' + ', '.join(map(_display, a['lines']))
        answer = summary
        if reasons:
            summary += ('<details><summary>Assessment evidence</summary>'
                        '<div style="max-height:20em;overflow:auto">' + ''.join(reasons) + '</div></details>')
        if full_text:
            summary += ('<details><summary>Full final report</summary>'
                        '<pre style="white-space:pre-wrap;overflow-wrap:anywhere;font:inherit;max-height:20em;overflow:auto">'
                        + escape(full_text) + '</pre></details>')
    else:
        summary = {'pending': 'Interpretation pending.', 'no_features': 'No features detected.',
                   'unavailable': 'Final assessment unavailable.'}[status]
        answer = summary
    form, meta = review_form(report, digest, rows, key, features, claims, reasons, answer)
    return dict(features=rows, key=key, summary='<h4>VINSI conclusion</h4>' + summary,
                feedback=form, feedback_meta=meta)


def forma_panel(reports, targetids, plots, widgets, marker, with_vi_widgets=True, scanner=None):
    """Bind feature selection to the live spectrum index and Prospect wavelength frame."""
    missing = dict(features=[], key=[], summary='No VINSI report for this target.')
    page_reports = [reports.get(target, missing) for target in targetids]
    first = page_reports[0]
    rows, key = first['features'], first['key']
    index = key[0] if key else 0
    feature = rows[index] if rows else None
    selected = RadioGroup(labels=[rows[i]['label'] for i in key], active=0 if key else None,
                          visible=bool(key), name='vinsi_key_features')
    options = [('', 'Follow pointer')] + [(str(i), row['label']) for i, row in enumerate(rows)]
    picker = Select(title='All detections · observed wavelength', options=options,
                    value=str(index) if feature else '', visible=bool(rows), name='vinsi_features')
    detail = Div(text=feature['evidence'] if feature else '', visible=bool(feature),
                 name='vinsi_evidence', sizing_mode='stretch_width')
    conclusion = Div(text=first['summary'], name='vinsi_conclusion', sizing_mode='stretch_width')
    content = column(selected, detail, picker, conclusion, sizing_mode='stretch_width')
    feedback = None
    template = ''
    no_feedback = 'No reviewable VINSI report for this target.'
    if with_vi_widgets:
        template = get_resources('templates')['vinsi_feedback.html'].replace('{picker}', picker.id)
        feedback = Div(text=template.replace('{form}', first.get('feedback', no_feedback)),
                       sizing_mode='stretch_width', name='vinsi_feedback')
        tabs = [TabPanel(title='Report', child=content), TabPanel(title='Inspector feedback', child=feedback)]
        content = Tabs(tabs=tabs, sizing_mode='stretch_width')
        js = get_resources('js')
        content.js_on_change('active', CustomJS(args=dict(picker=picker, scanner=scanner),
                             code=js['vinsi_drafts.js'] + js['vinsi_feedback.js']))
    panel = column(Div(text='<h3 style="margin:0">VINSI report</h3>'), content, width=320, name='vinsi_report')
    zoom_mark = Span(dimension='height', line_color=marker.line_color, line_dash='dashed', visible=False)
    band = BoxAnnotation(fill_color=marker.line_color, fill_alpha=0.12, line_alpha=0, visible=False)
    tag = Label(y=12, y_units='screen', x_offset=-5, text_align='right', text_font_size='10pt',
                text_color=marker.line_color, background_fill_color='white', background_fill_alpha=0.9,
                visible=bool(feature))
    if feature:
        x = feature['center']
        tag.x, tag.text = x, feature['id']
        marker.location = zoom_mark.location = x
        marker.visible = zoom_mark.visible = True
        plots.zoomfig.x_range.start, plots.zoomfig.x_range.end = x - 100, x + 100
        if feature['width'] and feature['width'] > 0:
            band.left, band.right = x - feature['width']/2, x + feature['width']/2
            band.visible = True
    plots.fig.add_layout(marker)
    plots.fig.add_layout(tag)
    plots.zoomfig.add_layout(zoom_mark)
    plots.zoomfig.add_layout(band)
    callback = CustomJS(args=dict(
        reports=page_reports, slider=widgets.ispectrumslider, feedback=feedback,
        feedback_template=template, no_feedback=no_feedback,
        selected=selected, picker=picker, detail=detail, conclusion=conclusion, marker=marker, tag=tag,
        zoom_mark=zoom_mark, band=band, zoom=plots.zoomfig.x_range, frame=widgets.waveframe_buttons,
        redshift=widgets.z_input), code=get_resources('js')['forma_report.js'])
    for widget, prop in [(widgets.ispectrumslider, 'value'), (picker, 'value'), (selected, 'active'),
                         (widgets.waveframe_buttons, 'active'), (widgets.z_input, 'value')]:
        widget.js_on_change(prop, callback)
    return panel
