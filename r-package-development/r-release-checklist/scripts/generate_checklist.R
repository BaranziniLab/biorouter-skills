#!/usr/bin/env Rscript
# Generate a release checklist for an R package
#
# Usage:
#   Rscript generate_checklist.R <new_version> [github_url]
#
# Arguments:
#   new_version: Target version for the release (e.g., "1.2.0")
#   github_url: (Optional) Full GitHub repository URL (e.g., "https://github.com/owner/repo")
#
# Output:
#   Markdown-formatted release checklist printed to stdout
#   Informational messages are printed to stderr
#
# Examples:
#   Rscript generate_checklist.R "1.2.0" "https://github.com/tidyverse/dplyr"
#   Rscript generate_checklist.R "1.2.0"

args <- commandArgs(trailingOnly = TRUE)
if (length(args) < 1) {
  cat("usage: Rscript generate_checklist.R <new_version> [github_url]\n", file = stderr())
  quit(status = 1)
}

if (!requireNamespace("usethis", quietly = TRUE)) {
  cat("Error: usethis package is not installed\n", file = stderr())
  cat("Install it with: install.packages('usethis')\n", file = stderr())
  quit(status = 1)
}

new_version <- args[1]
url <- if (length(args) >= 2) args[2] else NULL

# The version and the URL end up in a generated issue and in network calls, so
# refuse anything that is not a plain version or a plain GitHub repository URL.
if (!grepl("^[0-9]+([.-][0-9]+)*$", new_version)) {
  cat("Error: the version must be digits separated by dots or hyphens\n", file = stderr())
  quit(status = 1)
}
if (!is.null(url) && !grepl("^https://github[.]com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/?$", url)) {
  cat("Error: the URL must look like https://github.com/owner/repo\n", file = stderr())
  quit(status = 1)
}

# usethis:::release_checklist() and usethis:::cran_version() are internal and may
# change between usethis versions; say so plainly if they are not there.
ns <- asNamespace("usethis")
if (!exists("release_checklist", envir = ns, inherits = FALSE) ||
    !exists("cran_version", envir = ns, inherits = FALSE)) {
  cat("Error: this version of usethis does not have the internal functions this script uses.\n",
      file = stderr())
  cat("Write the checklist by hand from the usethis release documentation instead.\n",
      file = stderr())
  quit(status = 2)
}

on_cran <- !is.null(get("cran_version", envir = ns)())

target_repo <- if (!is.null(url)) list(url = url) else NULL
checklist <- get("release_checklist", envir = ns)(new_version, on_cran, target_repo)
cat(checklist, sep = "\n")
