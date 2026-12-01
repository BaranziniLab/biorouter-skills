# Provenance and credits: Hugging Science Resource Discovery

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from Scientific Agent Skills (K-Dense Inc.) and 2 more.

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Changes for Biorouter: Rebuilt natively from the public Hub documentation. No upstream text or code is taken.

## Ideas

- [Scientific Agent Skills](https://github.com/K-Dense-AI/scientific-agent-skills), a repository by K-Dense Inc., with Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel, Aubrey M. Brueckner (MIT): the idea of a curated scientific-resource catalogue as a starting point for Hub searches, and per-resource checks of the runtime and licence (skills/hugging-science). Ideas only, no text or code taken: 7 shared six-word runs between the item's current files and skills/hugging-science at c21d13b (its SKILL.md, references and script read), all common API call and argument-parser idioms, measured on 2026-12-01. Version read: c21d13b3cc2894680229ba9959a53281acb9200e. Cite: Timothy Kassis, Vinayak Agarwal, Yuhuan He, Darshil Patel and Aubrey M. Brueckner. Scientific Agent Skills: A Library of Procedural Knowledge for Research Agents. arXiv:2609.00065 (2026). doi:10.48550/arXiv.2609.00065.
- [Hugging Face skills](https://github.com/huggingface/skills), a repository by Hugging Face (Apache-2.0): the fields worth reading on a model record (safetensors metadata, tags, card data) and the hazards of a logged-in hf command-line tool. Ideas only, no text or code taken: 18 shared six-word runs between the item's current files and huggingface/skills at ec01082 (all command-line and API idioms such as an argparse formatter and a curl line to the public API), measured on 2026-12-01. Version read: ec0108293521ef698e451ec044e8b4feba6b732b.
- [hf-mcp-server](https://github.com/huggingface/hf-mcp-server), a repository by Hugging Face (MIT): the split between an anonymous public-read tool set and a token-bearing one, and the warning that Space calls can forward a token to third parties. Ideas only, no text or code taken: 2 shared six-word runs between the item's current files and hf-mcp-server at 8f33eb7 (both the same API import line), measured on 2026-12-01. Version read: 8f33eb7a038cf6286fcb93e3f5fec6a2eacaf5d6.

## Data and services

- [Hugging Face Hub (anonymous read API)](https://huggingface.co/api), a service by Hugging Face. Terms: each resource's own licence and gating terms govern its content, and the Hub's own terms govern use of the service (the terms page was not read when this record was written). How it is used: queried by the person's commands at run time, anonymously, for metadata and, when asked, for pinned files.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
No outside text, code or data ships with it, so it owes no other licence text.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
