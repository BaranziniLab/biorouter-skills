# Provenance and credits: Microscopy Image Analysis

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Adapted from Scientific Agent Skills by K-Dense Inc. (MIT).

Includes text or code from the sources below, changed for Biorouter. Their licences and copyright lines ship with it.

## Sources

| Source | Commit or version | Licence | Credit and people | Use and what | Files | Via |
|---|---|---|---|---|---|---|
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/cellprofiler` | commit `ec59a29a03d5`, taken 2026-11-22 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/cellprofiler at ec59a29, as this item's references/cellprofiler-assay.md (the former SKILL.md text, moved), assets/nuclei.cppipe, references/runtime-and-qc.md and scripts/nuclei_assay.py | `references/cellprofiler-assay.md`, `assets/nuclei.cppipe`, `references/runtime-and-qc.md`, `scripts/nuclei_assay.py` |  |
| [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): `K-Dense-AI/scientific-agent-skills`, `skills/omero-integration` | version 1.6, taken 2026-12-01 | MIT; Copyright (c) 2025 K-Dense Inc. | K-Dense Inc.; people: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner | code, text: skills/omero-integration at c21d13b, version 1.6: its operating contract, interface choice, connection pattern, bounded-read and write rules, condensed into references/omero-image-servers.md, and its configuration check (scripts/validate_config.py with the needed parts of scripts/omero_common.py) merged into scripts/omero_check_config.py | `references/omero-image-servers.md`, `scripts/omero_check_config.py` |  |

How each source asks to be cited:

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills): Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.

Changes for Biorouter: K-Dense-AI/scientific-agent-skills: the CellProfiler text of skills/cellprofiler is kept and moved from SKILL.md into references/cellprofiler-assay.md with link paths updated; skills/omero-integration is condensed into references/omero-image-servers.md and its configuration check is merged into scripts/omero_check_config.py. Written for Biorouter: the new SKILL.md routing, references/segmentation-routes.md, references/tracking-3d-timelapse.md, references/formats-ome-zarr-bioimageio.md, references/segmentation-qc.md and the scripts classical_segment.py, segmentation_qc.py and selftest.py.

## References

- [Cellpose documentation](https://cellpose.readthedocs.io/), by The Cellpose developers: How Cellpose versions 3 and 4 are called and tuned, summarised in original wording in references/segmentation-routes.md.
- [StarDist documentation](https://stardist.net/), by The StarDist developers: Pretrained models, thresholds and big-image prediction, summarised in original wording in references/segmentation-routes.md.
- [scikit-image documentation](https://scikit-image.org/docs/stable/), by The scikit-image contributors: Filters, thresholding, watershed and region properties behind the classical pipeline in references/segmentation-routes.md and scripts/classical_segment.py.
- [TrackMate documentation](https://imagej.net/plugins/trackmate/), by The TrackMate developers: What TrackMate detectors, linkers and exports are for, in references/tracking-3d-timelapse.md.
- [btrack documentation](https://btrack.readthedocs.io/), by The btrack developers: What btrack is for and how it handles gaps and divisions, in references/tracking-3d-timelapse.md.
- [trackpy documentation](https://soft-matter.github.io/trackpy/), by The trackpy developers: When trackpy suits point-like particles, in references/tracking-3d-timelapse.md.
- [OME-NGFF specification](https://ngff.openmicroscopy.org/), by The Open Microscopy Environment community: The chunked multiscale layout and its versions, summarised in references/formats-ome-zarr-bioimageio.md.
- [bioimage.io model documentation](https://bioimage.io/docs/), by The bioimage.io community: The model package and resource description concepts, summarised in references/formats-ome-zarr-bioimageio.md.
- [OMERO documentation](https://omero.readthedocs.io/), by The Open Microscopy Environment (OME) team: Version history and Python bindings guidance checked while condensing references/omero-image-servers.md.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: adapted it for Biorouter and wrote its routing, segmentation, tracking and QC guidance and helper scripts

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0 AND MIT.
The copyright lines and licence texts of its sources are in LICENSE-UPSTREAM.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
