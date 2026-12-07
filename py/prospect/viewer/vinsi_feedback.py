"""Build the offline inspector form for one version of a VINSI report."""

from html import escape
import json
import math


def _select(name, label, choices):
    options = ['<option value="">Unreviewed</option>']
    options.extend(f'<option value="{value}">{text}</option>' for value, text in choices)
    return f'<label>{label}<select name="{name}">{"".join(options)}</select></label>'


def _note(name, label):
    return f'<label>{label}<textarea name="{name}" rows="2"></textarea></label>'


def _section(title, body):
    return (f'<details><summary>{title}<small class="review-state"></small></summary>'
            f'<div class="body">{body}</div></details>')


def _top_features(features, cited_indices):
    """Preserve the report's citation ranking, then fill open slots by detector S/N."""
    cited = set(cited_indices)

    def snr_order(i):
        snr = features[i].get('snr')
        return -snr if snr is not None and math.isfinite(snr) else math.inf

    others = sorted((i for i in range(len(features)) if i not in cited), key=snr_order)
    for index in (cited_indices + others)[:3]:
        if index in cited:
            yield index, 'report_citation', 'Cited in the report'
        elif math.isfinite(snr_order(index)):
            yield index, 'detector_snr', 'Additional selection by CWT S/N'
        else:
            yield index, 'wavelength', 'Additional selection by wavelength (S/N unavailable)'


def review_form(report, digest, rows, cited_indices, features, claims, reasons, answer):
    """Keep display labels and durable measurement IDs together for export."""
    interpretation = report['interpretation']
    meta = dict(schema_version=1, targetid=str(report['targetid']), spectrum_id=report.get('spectrum_id'),
                report_sha256=digest, interpretation_status=interpretation['status'], features=[])
    sections = []
    for rank, (index, basis, description) in enumerate(_top_features(features, cited_indices), 1):
        row, obs = rows[index], features[index]
        mid = obs['measurement_id']
        meta['features'].append(dict(rank=rank, measurement_id=mid, center_A=obs['center_A'],
                                     feature_type=obs['feature_type'], selection=basis))
        choices = [('supported', 'Supported'), ('measurement', 'Measurement needs correction'),
                   ('artifact', 'Likely artifact'), ('uncertain', 'Cannot tell')]
        if claims[mid]:
            choices.insert(1, ('identification', 'Line identification needs correction'))
        sections.append(_section(f'{rank}. {row["label"]}',
                                 f'<p class="muted">{description}</p>'
                                 f'<button type="button" data-locate="{index}">Locate on spectrum</button>'
                                 f'<p>{row["evidence"]}</p>'
                                 + _select(f'feature_{rank}', 'Feature assessment', choices)
                                 + _note(f'feature_{rank}_note', 'Correction or comment (optional)')))
    if not sections:
        sections.append('<p>No measured features to review.</p>')
    if reasons:
        sections.append(_section('Reasoning', ''.join(reasons)
                                 + _select('reasoning', 'Does the evidence support the reasoning?', [
                                     ('supported', 'Supported'), ('partial', 'Partly supported'),
                                     ('unsupported', 'Unsupported'), ('uncertain', 'Cannot tell')])
                                 + _note('reasoning_note', 'Which inference would you change? (optional)')))
    elif interpretation['status'] == 'available':
        sections.append('<p>No reasoning was supplied.</p>')
    if interpretation['status'] == 'available':
        choices = [('agree', 'Agree'), ('disagree', 'Disagree'), ('uncertain', 'Cannot tell')]
        sections.append(_section('Final answer', f'<p>{answer}</p>'
                                 + _select('classification', 'Classification', choices)
                                 + _select('redshift', 'Redshift or deferral', choices)
                                 + '<label>Suggested class (optional)<input name="suggested_class"></label>'
                                   '<label>Suggested redshift (optional)<input name="suggested_z" '
                                   'type="number" step="any"></label>'
                                 + _note('answer_note', 'Reason for your correction (optional)')))
    else:
        sections.append(f'<p>{answer}</p>')
    info = escape(json.dumps(meta, ensure_ascii=False), quote=True)
    return (f'<form data-meta="{info}" autocomplete="off"><p class="muted">Target {meta["targetid"]}'
            ' · Review any item.</p>'
            '<label>Inspector initials (optional)<input name="inspector" maxlength="48"></label>'
            '<p class="muted">Change initials to switch drafts.</p>' + ''.join(sections)
            + _note('missed_evidence', 'What evidence was missed? Include the observed wavelength if known.')
            + '<button type="button" data-export disabled>Download feedback (JSON)</button>'
            '<p class="muted" role="status">Drafts stay in this browser.</p></form>')
