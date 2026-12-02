# Run: Rscript research-data-cleaning/tests/test_cleaning_recipes.R   (invented data only)
args = commandArgs(trailingOnly = FALSE)
here = dirname(sub("--file=", "", args[grep("--file=", args)]))
source(file.path(here, "..", "scripts", "cleaning_recipes.R"))

fails = character()
check = function(name, ok){
  if(!isTRUE(ok)) fails <<- c(fails, name)
}
errors = function(expr){
  inherits(try(expr, silent = TRUE), "try-error")
}

people = tibble(id = 1:5, age = c(17, NA, 40, 41, -99), arm = c("1", "2", "1", "2", "1"))

cleaned = recode_sentinels(people, list(age = -99))
check("sentinel recoded in its own column only", is.na(cleaned$age[5]) && cleaned$id[5] == 5)

res = exclude_where(cleaned, new_log(), "Age under 18", age < 18, reason = "protocol")
check("filter_out keeps the NA rows", nrow(res$data) == 4 && sum(is.na(res$data$age)) == 2)
check("plain filter would have lost them", nrow(filter(cleaned, !(age < 18))) == 2)
check("log records N", res$log$n_before == 5 && res$log$n_after == 4)
res2 = exclude_where(res$data, res$log, "Age is missing", is.na(age))
check("steps chain", nrow(res2$log) == 2 && res2$log$n_before[2] == 4 && res2$log$n_after[2] == 2)
check("a step that does not continue is refused", errors(add_step(res2$log, "gap", 9, 8)))
check("flow percentages", all(exclusion_flow(res2$log)$pct_of_start == c(20, 40)))
check("sentinel counts", unname(sentinel_counts(people, list(age = -99))) == 1)
check("a map for a missing column is refused", errors(recode_sentinels(people, list(nope = 1))))

sites = tibble(arm = c("1", "2"), arm_name = c("control", "treated"))
joined = checked_join(people, sites, by = "arm")
check("lookup join keeps rows", nrow(joined) == nrow(people))
dup_sites = bind_rows(sites, tibble(arm = "1", arm_name = "again"))
check("repeated lookup key is refused", errors(checked_join(people, dup_sites, by = "arm")))
check("inner join with unmatched = error refuses an unmatched row", errors(checked_join(people, sites[1, ], by = "arm", how = "inner", unmatched = "error")))
check("left join with unmatched = error refuses an unused lookup row", errors(checked_join(people, bind_rows(sites, tibble(arm = "9", arm_name = "x")), by = "arm", unmatched = "error")))
counts = unmatched_key_counts(people, sites[1, ], by = "arm")
check("unmatched counts", counts[["left_rows_without_partner"]] == 2 && counts[["right_rows_without_partner"]] == 0)

na_left = tibble(k = c("a", NA), v = 1:2)
na_right = tibble(k = c("a", NA), w = 3:4)
check("a missing key does not match a missing key", is.na(checked_join(na_left, na_right, by = "k", relationship = "one-to-one")$w[2]))
check("dplyr default would have matched them", !is.na(left_join(na_left, na_right, by = "k")$w[2]))

check("pad_id restores width", identical(pad_id(c("7", "123", "00012"), 5), c("00007", "00123", "00012")))
check("recode covers the planned values", identical(recode_arm(c("1", "treated")), c("control", "treated")))
check("recode fails on an unplanned value", errors(recode_arm(c("1", "9"))))

if(length(fails) > 0){
  cat("FAILED:", paste(fails, collapse = "; "), "\n")
  quit(status = 1)
}
cat("all recipe checks passed\n")
