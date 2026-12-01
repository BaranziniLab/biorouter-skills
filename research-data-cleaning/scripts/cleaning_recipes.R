# Cleaning recipes in the Biorouter R house style (= assignment, |> pipe).
# Needs dplyr 1.2.0 or later (filter_out, join relationship, unmatched, case_when .unmatched).
# Source this file in a scratch session; it defines functions and runs nothing.

suppressPackageStartupMessages(library(dplyr))

new_log = function(){
  tibble(step = character(), n_before = integer(), n_after = integer(), reason = character())
}

add_step = function(log, step, n_before, n_after, reason = ""){
  if(nrow(log) > 0 && tail(log$n_after, 1) != n_before){
    stop("Step '", step, "' starts at N=", n_before, " but the previous step ended at N=", tail(log$n_after, 1))
  }
  bind_rows(log, tibble(step = step, n_before = n_before, n_after = n_after, reason = reason))
}

# Remove the rows where the condition is TRUE. A row whose condition is NA is kept, which is
# the point of filter_out(): filter(!(age < 18)) would also drop the NA rows without saying so.
exclude_where = function(data, log, step, ..., reason = ""){
  out = data |> filter_out(...)
  list(data = out, log = add_step(log, step, nrow(data), nrow(out), reason))
}

exclusion_flow = function(log){
  start = if(nrow(log) > 0) log$n_before[1] else NA_integer_
  log |>
    mutate(removed = n_before - n_after, pct_of_start = round(100 * removed / start, 1))
}

# Recode sentinel codes to NA, one column at a time. The map names the column for each code
# set, so -99 can be missing in one column and a real value in another.
recode_sentinels = function(data, map){
  stopifnot(is.list(map), !is.null(names(map)), all(names(map) %in% names(data)))
  for(col in names(map)){
    data[[col]] = replace(data[[col]], data[[col]] %in% map[[col]], NA)
  }
  data
}

sentinel_counts = function(data, map){
  vapply(names(map), function(col) sum(data[[col]] %in% map[[col]], na.rm = TRUE), numeric(1))
}

# A lookup join must neither multiply nor lose rows. relationship stops a repeated key on the
# lookup side, and the row count is checked afterwards. unmatched = "error" means different
# things by join: in a left join it stops a lookup (y) row that matched nothing; in an inner
# join it stops an unmatched row on either side. To learn which x rows have no partner before a
# left join, read unmatched_key_counts(). na_matches = "never" stops a missing key matching a
# missing key on the other side, which dplyr would otherwise do.
checked_join = function(x, y, by, relationship = "many-to-one", how = c("left", "inner"), unmatched = "drop"){
  how = match.arg(how)
  joiner = if(how == "left") left_join else inner_join
  out = joiner(x, y, by = by, relationship = relationship, unmatched = unmatched, na_matches = "never")
  if(how == "left" && nrow(out) != nrow(x)){
    stop("Left join changed the row count from ", nrow(x), " to ", nrow(out))
  }
  out
}

# Counts of keys with no partner on each side. Counts only, never the keys themselves.
unmatched_key_counts = function(x, y, by){
  c(left_rows_without_partner = nrow(anti_join(x, y, by = by)),
    right_rows_without_partner = nrow(anti_join(y, x, by = by)))
}

# Identifier padding restored to a stated width. Only for identifiers kept as text.
pad_id = function(x, width){
  x = as.character(x)
  paste0(strrep("0", pmax(width - nchar(x), 0)), x)
}

# A recode that must cover every row: .unmatched = "error" fails on a value nobody planned for.
recode_arm = function(arm){
  case_when(
    arm %in% c("1", "control") ~ "control",
    arm %in% c("2", "treated") ~ "treated",
    .default = NULL,
    .unmatched = "error"
  )
}
