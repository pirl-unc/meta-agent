# The folders you go to in RStudio, one function per folder.
#
# In ~/.Rprofile on the machine that runs RStudio:
#
#     if (interactive()) source("/proj/bgvincentlab/users/dbortone/agent_work/meta/tools/rprofile_agents.R")
#
# The guard is the whole of it: an R session that is not interactive, which is every
# Rscript, every R CMD build and every job that computes, defines nothing and pays for
# nothing. The file guards itself the same way, so a session that sources it by accident
# is left as it was.
#
# hess_pm() takes the file browser to the Hess project manager's folder, meta() to the
# Meta-Agent's, hess_data() to the data the Hess lab delivered. places() lists them all.
# Each returns its path, so setwd(hess_pm()) and list.files(hess_data()) read as ordinary
# R, and hess_pm(cd = TRUE) does the setwd for you.
#
# The names come from tools/places.py beside this file, which is also where the terminal
# reads the names it starts agents with: a project's own agent_registry.yaml, and this
# machine's system/config.yaml for the data each project was given. So the two sets of
# names cannot drift apart, and a new agent in a registry has its name here at your next
# start. A shell name is written with hyphens (hess-pm starts that agent) and an R name
# with underscores (hess_pm() goes to its folder), because R reads a hyphen as minus.
#
# The functions are attached as "agent_places" rather than written into the global
# environment, so rm(list = ls()) does not take them with it and anything of your own
# keeps its name.

if (interactive()) {

  local({

    agent_tree <- Sys.getenv("AGENT_TREE", unset = "/proj/bgvincentlab/users/dbortone/agent_work")
    tool <- file.path(agent_tree, "meta", "tools", "places.py")

    say <- function(...) message("agent places: ", ...)

    place_function <- function(path, what) {
      force(path)
      force(what)
      function(cd = FALSE) {
        if (!dir.exists(path)) {
          say("no folder is at ", path, " on this machine")
        } else if (requireNamespace("rstudioapi", quietly = TRUE) &&
                   rstudioapi::isAvailable()) {
          rstudioapi::filesPaneNavigate(path)
        }
        if (isTRUE(cd)) setwd(path)
        message(path)
        invisible(path)
      }
    }

    listing <- function(rows) {
      force(rows)
      function(pattern = NULL) {
        shown <- rows
        if (!is.null(pattern)) {
          shown <- rows[grepl(pattern, rows$name) | grepl(pattern, rows$path), ]
        }
        if (nrow(shown) == 0) {
          message("no folder name matches ", pattern)
        } else {
          width <- max(nchar(shown$name))
          for (i in seq_len(nrow(shown))) {
            cat(formatC(shown$name[i], width = -width), " ", shown$path[i], "\n", sep = "")
          }
        }
        invisible(shown)
      }
    }

    if (!file.exists(tool)) {
      say("no name is defined, because this machine has no ", tool)
    } else {
      out <- suppressWarnings(try(system2("python3", c(shQuote(tool), "--places"),
                                          stdout = TRUE, stderr = TRUE), silent = TRUE))
      failed <- inherits(out, "try-error") ||
        (!is.null(attr(out, "status")) && attr(out, "status") != 0)
      parts <- if (failed) list() else strsplit(out, "\t", fixed = TRUE)
      parts <- parts[vapply(parts, length, integer(1)) == 3L]

      if (failed || length(parts) == 0) {
        say("the folder names could not be read, so none is defined. The reason:")
        message(paste(as.character(out), collapse = "\n"))
      } else {
        rows <- data.frame(name = vapply(parts, `[`, character(1), 1),
                           path = vapply(parts, `[`, character(1), 2),
                           what = vapply(parts, `[`, character(1), 3),
                           stringsAsFactors = FALSE)
        env <- new.env(parent = emptyenv())
        taken <- character(0)
        for (i in seq_len(nrow(rows))) {
          name <- rows$name[i]
          # A name something else already answers to is left alone: a shortcut is not
          # worth a session where an everyday function means something new.
          if (exists(name, envir = globalenv(), inherits = TRUE)) {
            taken <- c(taken, name)
          } else {
            assign(name, place_function(rows$path[i], rows$what[i]), envir = env)
          }
        }
        assign("places", listing(rows), envir = env)
        while ("agent_places" %in% search()) detach("agent_places", character.only = TRUE)
        attach(env, name = "agent_places", warn.conflicts = FALSE)

        say(nrow(rows), " folders: places() lists them, hess_pm() goes to one")
        if (length(taken) > 0) {
          say("not defined, because R already uses the name: ",
              paste(taken, collapse = ", "))
        }
        if (!requireNamespace("rstudioapi", quietly = TRUE)) {
          say("the file browser follows these once the rstudioapi package is installed: ",
              "install.packages(\"rstudioapi\")")
        }
      }
    }
  })

}
