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
# Meta-Agent's, hess_raw() to the raw data the Hess lab delivered. places() lists them.
# Each returns its path, so setwd(hess_pm()) and list.files(hess_raw()) read as ordinary
# R, and hess_pm(cd = TRUE) does the setwd for you. A name goes to a subfolder of its own
# when you give it one, as in a shell: hess_pm("output").
#
# The names come from tools/places.py beside this file, which is where the terminal reads
# its names too: a project's own agent_registry.yaml, and this machine's
# system/config.yaml for the data each project was given. So a name means the same thing
# in both places and a new agent in a registry has its name here at your next start.
#
# A hyphen starts an agent and an underscore goes to a folder: hess-pm opens a session of
# the Hess project manager in a terminal, hess_pm takes a shell to its folder, and
# hess_pm() takes the RStudio file browser there. R reads a hyphen as minus, which is why
# the two are spelled apart.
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
      function(sub = NULL, cd = FALSE) {
        where <- if (is.null(sub) || !nzchar(sub)) path else file.path(path, sub)
        if (!dir.exists(where)) {
          say("no folder is at ", where, " on this machine")
        } else if (requireNamespace("rstudioapi", quietly = TRUE) &&
                   rstudioapi::isAvailable()) {
          rstudioapi::filesPaneNavigate(where)
        }
        if (isTRUE(cd)) setwd(where)
        message(where)
        invisible(where)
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
