---
name: r-scripting
description: "R house style: = for assignment, the native pipe |>, no space before parentheses, snake_case names, minimal comments, reproducible projects (renv, here, set.seed, sessionInfo), safe habits for paths, queries, shell calls and credentials, and precedence over upstream R examples; inside a package the package's own formatter wins. Routes package-building and performance work to their own skills. Apply whenever writing, editing or reviewing R code."
license: Apache-2.0
user-invocable: false
metadata:
  version: "1.2.0"
  origin: "ideas-derived"
  credit: "Made by the Baranzini Lab (Wanjun Gu, UCSF), with ideas from awesome-copilot (package check) (GitHub, Inc.)."
  curated_by: "Curated and organized by Wanjun Gu, Baranzini Lab, UCSF."
---

# R Scripting Conventions

Always follow these rules when writing any R code:

## Precedence over upstream examples

These conventions are the house style for new code and for code you edit. Many bundled examples, including every Biomedical bundle's R snippets and the Posit tidyverse style guide, use `<-` and `%>%`. When you write new code from such an example, write it in the house style below. When you quote an upstream example, or edit a file that already follows another style consistently, keep that file's style rather than mixing the two in one file.

## Inside a package, the package's formatter wins

When you edit an R package that already has a formatter configured, follow it instead of this page. An `air.toml` means the package uses `air`, so run `air` only then. A `.lintr` or a styler setup means follow that. Packages written in the tidyverse style use `<-` and `%>%` consistently, and mixing in `=` and `|>` for one function makes a worse diff. This page is for new scripts, analysis projects and code you write outside such a package.

Beware that `styler` and `lintr` defaults rewrite `=` to `<-`. Do not run them over house-style code without configuring them to leave assignments alone.

## Assignment

Always use `=` instead of `<-` for all assignments — variables, function results, intermediate objects, everything.

```r
data = read.csv("data.csv")
result = lm(y ~ x, data = df)
```

## Piping

Always use the native pipe `|>` instead of `%>%` whenever possible.

```r
df |> filter(x > 0) |> summarise(mean_y = mean(y))
```

## Names

Use `snake_case` for variables, functions and column names you create. Keep the original names of columns that come from a data source, and rename them once, near the top, with `janitor::clean_names()` or an explicit `rename()`.

## Spacing around function calls and control flow

Do not add a space before `(` in function calls, function definitions, or control flow keywords:

```r
# correct
function(){

}

if(condition){

}

for(i in seq){

}

mean(x)
```

```r
# wrong
function () { }
if (condition) { }
for (i in seq) { }
mean (x)
```

## Reproducible projects

- Keep each analysis in its own project folder with `renv`: `renv::init()` once, `renv::snapshot()` after you add or update a package, and `renv::restore()` on another computer. Commit `renv.lock`.
- Build paths from the project root with `here::here()` (or `fs::path()`), never `setwd()`.
- Set the seed where a result depends on it: `set.seed(2026)` at the top of a script, or `withr::with_seed(2026, code)` to keep it local to one step. Write the seed next to the result.
- End a reported analysis by saving `sessionInfo()` (or `sessioninfo::session_info()`) to a text file next to the results.
- Read data with typed readers (`readr::read_csv(col_types = ...)`), so a column does not change type when the data changes.

## Safe habits

- Never `eval(parse(text = ...))` on text you did not write.
- Pass values to a database as parameters: `DBI::dbGetQuery(con, "SELECT * FROM visits WHERE site = ?", params = list(site))`, or `glue::glue_sql()` with the connection. Never paste a value into a query string.
- Run shell commands as a vector of arguments: `processx::run("gzip", c("-k", path))`, or `system2("gzip", args = c("-k", shQuote(path)))`. Never build a command line by pasting.
- Read credentials with `Sys.getenv("NAME")` or the `keyring` package, and never print or log them.

## Before you install a package you chose

Check a package name before installing it when you picked it, not when the person named it. Language models invent plausible package names, and someone can register one on purpose. Use only the official registries:

1. Confirm the name on CRAN (`tools::CRAN_package_db()` or the package's CRAN page) or Bioconductor (`BiocManager::available("name")`, or its Bioconductor page), and that it is the package you mean. Check the archived list too: a package removed from CRAN is not installable from CRAN.
2. Look at its URL field (does it point at the repository you expect), its first release date and its maintainer. A very new package with no repository, or one letter away from a well-known name, is reported to the person and not installed.
3. After you install it, `renv::snapshot()` records the version you reviewed.
4. In a private chat, never send an internal or unpublished package name to an outside service. Check only public names.

## Comments

- Keep comments minimal — one short inline comment at most per logical block
- Only add a comment if the logic is genuinely non-obvious; omit otherwise
- Do not write block comments or multi-line comment headers

## Joins and filters that do not lose rows quietly

State what a join should do, so a wrong key fails loudly (`filter_out()` and `.unmatched` in `case_when()` need dplyr 1.2 or later):

```r
visits |> left_join(sites, by = join_by(site_id), relationship = "many-to-one", na_matches = "never")
labs |> inner_join(specimens, by = join_by(specimen_id), relationship = "many-to-one", unmatched = "error")
```

- Declare `relationship` on every join whose cardinality you know, and compare `nrow()` before and after.
- `na_matches = "never"` stops a missing key matching a missing key. `unmatched = "error"` in an inner join stops a row on either side that finds no partner.
- To drop rows by a condition without also dropping the rows where it is `NA`, use `filter_out()`, not `filter(!(...))`:

```r
people |> filter_out(age < 18)
people |> mutate(group = case_when(arm == "1" ~ "control", arm == "2" ~ "treated", .unmatched = "error"))
```

- `case_when(..., .unmatched = "error")` fails on a value no branch covers instead of returning `NA`.

Cleaning, exclusion flows, codebooks and join validation for study data are in `research-data-cleaning`.

## Where other R work goes

- Building, testing, documenting or releasing an R package (`DESCRIPTION`, roxygen2, testthat, `R CMD check`, CRAN): load `r-package-development`.
- Making R code faster or lighter on memory (profiling, vectorisation, data.table, parallel work): load `high-performance-r`.
- Plotting with ggplot2: load `ggplot-visualization`, which owns the plotting style.
- Running code in the person's live R session: use the gptr extension when it is installed.
