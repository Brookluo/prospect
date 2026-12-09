========
prospect
========

Digging into DESI spectra, looking for stuff.
---------------------------------------------

|Actions Status| |Coveralls Status| |Documentation Status|

Prospect provides a tool to visually inspect DESI spectra, especially in order to
carry out coordinated visual inspection campaigns of specific datasets.

The software can be used within Jupyter notebooks, or can be used as a standalone code
to create (standalone) HTML pages.

.. image:: screenshot.png
    :alt: Prospect Screenshot

.. |Actions Status| image:: https://github.com/desihub/prospect/workflows/CI/badge.svg
    :target: https://github.com/desihub/prospect/actions
    :alt: GitHub Actions CI Status

.. |Coveralls Status| image:: https://coveralls.io/repos/desihub/prospect/badge.svg?branch=main
    :target: https://coveralls.io/github/desihub/prospect?branch=main
    :alt: Test Coverage Status

.. |Documentation Status| image:: https://readthedocs.org/projects/desi-prospect/badge/?version=latest
    :target: http://desi-prospect.readthedocs.org/en/latest/
    :alt: Documentation Status

What it does
~~~~~~~~~~~~

* Provides an interactive spectral viewer for DESI data at NERSC without
  needing to download or install anything locally.
* All DESI spectra can be displayed, eg. individual exposures, coadds, etc.
* Interative zoom and pan
* User-defined smoothing
* Shows noise estimated for each spectrum.
* Mouse over a region of the spectrum to get a real-time zoom in a sub-window;
  this is handy for inspecting narrow emission lines without zooming in and out
  on each one.
* Highlight common emission / absorption lines.
* Restframe wavelengths
* Shows redrock results including the redshift, ZWARN flags, and the
  best fit model.
* User-defined redshift
* Show redrock's Nth best fit in addition to the best fit model.
* Shows TARGETID and targeting bits from DESI_TARGET, MWS_TARGET,
  and BGS_TARGET, and more target info like mags and shapes.
* Display imaging of target.
* Buttons for saving visual inspection results before moving to next target.


What it doesn't do (yet)
~~~~~~~~~~~~~~~~~~~~~~~~

Any of these could be added later but don't yet exist.
If you really want a feature, please consider contributing it.

* Show masks
* Displaying model of 2D sky-subtracted raw data


Examples
~~~~~~~~

Usage within Jupyter notebooks: see example notebooks in `doc/nb`.

Creating standalone HTML pages: see example scripts in `bin/example_prospect_pages.sh`

To show VINSI’s feature measurements and final assessment next to the spectrum,
pass a VINSI run directory (one target subdirectory per spectrum), a target
directory, or one version 1 ``vi_report.json``. For example::

    prospect_pages --spectra_files coadd.fits --vinsi_reports vinsi-results/ --outputdir pages/

The Python viewer accepts the same input through ``plotspectra(..., vinsi_reports=...)``.
Prospect embeds the report for each matching DESI TARGETID when generating the page.
Select a cited feature or choose any detection in observed wavelength order to
mark the main plot and pin the zoom panel. Select **Follow pointer** to resume
hover zoom. Expand **Full final report** to read the accompanying ``final_report.md``
when present. For spectra with no targeting or imaging metadata, use
``--mask_type none --no_imaging``.

In the VINSI panel, open **Inspector feedback** to review up to three features.
The viewer follows the report's citation order (shared hypotheses first) and
fills any remaining slots by CWT signal-to-noise, breaking ties by wavelength.
**Locate on spectrum** pins the same detection on the spectrum and zoom plot.
Expand **Reasoning** to flag an unsupported inference. Under **Final answer**,
assess classification and redshift independently and enter corrections if known.
The missed-evidence field accepts additional features, artifacts, or intervals.

Enter your initials once in **Inspector initials (VI and feedback)** beside the
VI filename. Use the same initials to reopen feedback drafts for the same
target and report in this browser. Blank initials use anonymous feedback drafts.
Use **Download VI + feedback** once after reviewing the spectra on a page.
The CSV includes one row for each spectrum with VI results, report feedback,
or both. The standard VI columns come first. The VINSI columns carry the
feedback, feature measurement IDs, and SHA-256 of the original report.
Unanswered feedback fields are empty. After reopening the page, use
**Recover auto-saved VI** to restore the standard VI entries before exporting.

-----

:Eric Armengaud: Saclay - CEA
:Stephen Bailey: Lawrence Berkeley National Lab
:Benjamin Weaver: NSF NOIRLab
