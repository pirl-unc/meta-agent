# Self-test for rprofile_agents.R, run where it matters: the RStudio console.
#
#     source("/proj/bgvincentlab/users/dbortone/agent_work/meta/tools/test_rprofile_agents.R")
#
# What it pins is the pair of promises the file makes. An interactive session gets one
# working function per folder, each returning a path that is really there. A session
# that is not interactive gets nothing at all, so no job and no Rscript pays for a
# reading of the registries or carries names it never types. It ends with the count of
# expectations that failed, and does the work of none of them unless that count is zero.

local({

  here <- "/proj/bgvincentlab/users/dbortone/agent_work/meta/tools"
  if (!dir.exists(here)) here <- getwd()
  profile <- file.path(here, "rprofile_agents.R")
  tool <- file.path(here, "places.py")

  failed <- character(0)
  expect <- function(ok, what) {
    cat(if (isTRUE(ok)) "ok    " else "FAIL  ", what, "\n", sep = "")
    if (!isTRUE(ok)) failed <<- c(failed, what)
  }

  expect(interactive(), "this check is running in an interactive session, as RStudio is")
  expect(file.exists(profile), paste("the startup file is at", profile))

  source(profile)

  expect("agent_places" %in% search(), "sourcing it attaches the folder names")
  expect(exists("places"), "places() is defined, which lists them")

  rows <- read.delim(pipe(paste("python3", shQuote(tool), "--places")), header = FALSE,
                     sep = "\t", quote = "", comment.char = "", stringsAsFactors = FALSE)
  names(rows) <- c("name", "path", "what")
  expect(nrow(rows) > 0, "the names come from places.py, the file the terminal reads too")

  defined <- vapply(rows$name, exists, logical(1))
  expect(all(defined),
         paste("every folder has its function:",
               if (all(defined)) "all of them" else paste(rows$name[!defined], collapse = ", ")))

  first <- rows$name[1]
  went <- suppressMessages(get(first)())
  expect(identical(went, rows$path[1]),
         paste(first, "() returns the path it opens", sep = ""))
  expect(dir.exists(went), paste("that folder is really there:", went))

  pm <- rows$name[grepl("_pm$", rows$name)]
  expect(length(pm) > 0 && all(vapply(pm, exists, logical(1))),
         paste("each project manager has a name of its own:", paste(pm, collapse = ", ")))

  # Nothing is defined where nobody is typing. A child R session is the only honest way
  # to check it, because this one is interactive by definition.
  script <- tempfile(fileext = ".R")
  writeLines(c(sprintf("source(%s)", deparse(profile)),
               'cat("agent_places" %in% search(), "\\n")'), script)
  out <- system2(file.path(R.home("bin"), "Rscript"), c("--vanilla", shQuote(script)),
                 stdout = TRUE, stderr = TRUE)
  expect(any(grepl("FALSE", out)) && !any(grepl("TRUE", out)),
         "a session that is not interactive defines nothing and reads no registry")

  cat("\n", length(failed), " expectation(s) failed\n", sep = "")
  invisible(length(failed))
})
