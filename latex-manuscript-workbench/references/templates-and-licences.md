# Templates, classes and licences

> **What this is.** The catalog's single policy for LaTeX publisher files, and what to do instead of bundling one.
> **Status:** Current.
> **Audience:** the agent asked to "use the journal's template".

## The policy

**This skill bundles no publisher class (`.cls`), style (`.sty`) or bibliography style (`.bst`).** A venue's files carry the
venue's licence or copyright, often with terms on redistribution and modification, and a class bundled once goes stale. Many LaTeX
classes are under the LaTeX Project Public License (LPPL), which allows use and distribution under conditions (a modified file
must be renamed, and the change stated), so even a freely licensed class is not copied around casually.

Instead:

1. **Get the files from their source:** CTAN for a class on CTAN (`ctan.org/pkg/<name>`), or the venue's author kit page.
   Give the person the link; let them download and place the files in the project folder.
2. **Record the licence** of what they placed: the licence line in the file header or the kit's licence file, in the
   hand-over note. If it is not stated, say so.
3. **Do not edit a class file.** Change the paper, or ask the venue. If the person edits a class, they own it; LPPL expects it renamed.
4. **Build in the sandbox with the files in the project folder** (`sandboxed-builds.md`): the sandbox does not see the person's own
   texmf tree.
5. **For a venue you cannot name**, use a standard class (`article`) and the person's instructions, and say it is a stand-in.

## What not to do

- Do not paste a publisher's class text into the chat or a reference file "so it is available".
- Do not strip a licence header, rename a class to hide where it came from, or merge two classes.
- Do not write your own imitation of a named journal's look and call it that journal's template.
- Do not submit the stand-in as the venue's format; formatting compliance is `research-evaluation-venues`' question.

## Related documentation

- `sandboxed-builds.md`
- `sources.md`
