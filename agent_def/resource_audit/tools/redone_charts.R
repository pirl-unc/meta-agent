#!/usr/bin/env Rscript
# Draws the two charts of the work the system did twice (RES-R04) from the tables
# tools/redone.py writes, with ggplot2, as SVG through Cairo.
#
#   Rscript tools/redone_charts.R OVER_TIME.csv CAUSES.csv OVER_TIME.svg CAUSES.svg SPAN SKILL_SPAN
#
# OVER_TIME.csv: panel, day, series, value (one row per day and series).
# CAUSES.csv:    panel, label, value, n (one row per cause, already ranked).
suppressPackageStartupMessages({
  library(ggplot2)
  library(Cairo)
})

args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 6)
over <- read.csv(args[1], stringsAsFactors = FALSE)
causes <- read.csv(args[2], stringsAsFactors = FALSE)
span <- args[5]
skill_span <- args[6]

# The dataviz skill's reference palette, light mode, categorical slots in order.
SERIES <- c("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948")
SURFACE <- "#fcfcfb"; INK <- "#0b0b0b"; INK2 <- "#52514e"; GRID <- "#e4e3df"

base_theme <- theme_minimal(base_size = 11, base_family = "Helvetica") +
  theme(plot.background = element_rect(fill = SURFACE, colour = NA),
        panel.grid.major.x = element_blank(), panel.grid.minor = element_blank(),
        panel.grid.major.y = element_line(colour = GRID, linewidth = 0.4),
        text = element_text(colour = INK2), plot.title = element_text(colour = INK, face = "bold"),
        strip.text = element_text(colour = INK, face = "bold", hjust = 0),
        plot.title.position = "plot",
        legend.position = "right", legend.text = element_text(colour = INK))

panels <- c(replies = "Replies a hook refused, in thousand characters written again, by the rule that refused them",
            jobs = "Jobs that ended without completing and were requested again, in CPU-hours held, by the cause their record names",
            skills = paste0("Skills a session loaded a second time, in thousand characters of context paid again, by skill (", skill_span, ")"))

# Over time: one stacked-bar panel per half, its own y scale, colours fixed by series order.
draw_over_time <- function(path) {
  plots <- lapply(names(panels), function(p) {
    d <- over[over$panel == p, , drop = FALSE]
    d$day <- as.Date(d$day)
    if (p != "jobs") d$value <- d$value / 1000
    ndays <- length(unique(d$day))
    lev <- unique(d$series)
    d$series <- factor(d$series, levels = lev)
    ggplot(d, aes(day, value, fill = series)) +
      geom_col(width = 0.7, colour = SURFACE, linewidth = 0.5) +
      scale_fill_manual(values = setNames(SERIES[seq_along(lev)], lev), name = NULL) +
      scale_x_date(date_labels = "%b %d", date_breaks = if (ndays > 10) "1 week" else "1 day") +
      scale_y_continuous(limits = c(0, NA), expand = expansion(mult = c(0, 0.05))) +
      labs(x = NULL, y = NULL, subtitle = panels[[p]]) + base_theme
  })
  CairoSVG(path, width = 11, height = 10.5, bg = SURFACE)
  grid::grid.newpage()
  grid::pushViewport(grid::viewport(layout = grid::grid.layout(4, 1, heights = grid::unit(c(0.05, 0.3167, 0.3167, 0.3166), "npc"))))
  grid::grid.text(paste("Work done twice, per day (UTC),", span), x = 0.02, hjust = 0,
                  gp = grid::gpar(fontface = "bold", fontsize = 14, col = INK),
                  vp = grid::viewport(layout.pos.row = 1))
  for (i in seq_along(plots)) print(plots[[i]], vp = grid::viewport(layout.pos.row = i + 1))
  invisible(dev.off())
}

# Causes: one ranked horizontal bar per cause, count beside its value.
draw_causes <- function(path) {
  d <- causes
  d$shown <- ifelse(d$panel != "jobs", d$value / 1000, d$value)
  d$text <- ifelse(d$panel != "jobs", sprintf("%sk (%d)", format(round(d$shown), big.mark = ","), d$n),
                   sprintf("%.1f (%d)", d$shown, d$n))
  d$key <- paste(d$panel, d$label, sep = "\r")
  d$key <- factor(d$key, levels = rev(d$key))
  d$panel <- factor(d$panel, levels = names(panels),
                    labels = c("Replies: thousand characters written again (count in brackets)",
                               "Jobs: CPU-hours held by the run that was redone (count in brackets)",
                               paste0("Skills loaded again, ", skill_span, ": thousand characters (count in brackets)")))
  g <- ggplot(d, aes(shown, key, fill = panel)) +
    geom_col(width = 0.65) +
    geom_text(aes(label = text), hjust = -0.1, size = 3.2, colour = INK2) +
    scale_y_discrete(labels = function(k) sub("^[^\r]*\r", "", k)) +
    scale_x_continuous(expand = expansion(mult = c(0, 0.25))) +
    scale_fill_manual(values = SERIES[1:3], guide = "none") +
    facet_wrap(~panel, ncol = 1, scales = "free") +
    labs(x = NULL, y = NULL, title = paste("Causes of work done twice, ranked by cost,", span)) +
    base_theme + theme(panel.grid.major.y = element_blank(),
                       panel.grid.major.x = element_line(colour = GRID, linewidth = 0.4),
                       axis.text.y = element_text(colour = INK))
  h <- 1.6 + 0.3 * nrow(d)
  ggsave(path, g, device = CairoSVG, width = 13, height = h, bg = SURFACE)
}

draw_over_time(args[3])
draw_causes(args[4])
