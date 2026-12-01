# Provenance and credits: Hookify (Hooks)

<!-- Generated from catalog.json by scripts/render-readme.mjs. Do not edit by hand. -->

Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from the hookify plugin (Anthropic).

Written by the Baranzini Lab. The sources below shaped its design; none of their text or code is included.

Changes for Biorouter: Rewritten to write enforced Biorouter hooks in \<project\>/.biorouter/hooks.yaml. Version 1.1.1 makes the block-sensitive-files rule read both tool_input.path and tool_input.file_path.

## Ideas

- [the hookify plugin](https://github.com/anthropics/claude-plugins-official/tree/de573bd84695c6657b28f05ffe32c37bb54d1f55/plugins/hookify), a repository by Anthropic, with Noah Zweben, Daisy Hollman, Pete Blois, Mohamed Hegazy (Apache-2.0): the warn-and-block design, the conversation scan and the four example rules. Ideas only, no text or code taken: 3 shared six-word runs with plugins/hookify at de573bd (8149 upstream words), measured on 2026-11-27. Version read: de573bd84695c6657b28f05ffe32c37bb54d1f55.

## Contributors

- Wanjun Gu, Baranzini Lab, UCSF: wrote it

## Licences

The archive's LICENSE file is the Apache License 2.0; it covers Biorouter's own text in this folder. Copyright 2026 Baranzini Lab, University of California, San Francisco.
The item as a whole is licensed under Apache-2.0.
No outside text, code or data ships with it, so it owes no other licence text.

Curated and organized by Wanjun Gu, Baranzini Lab, UCSF.
