#!/usr/bin/env Rscript
# Draws the calls on the user over time (RES-R13) from the table tools/attention.py
# writes, with ggplot2, as SVG through Cairo.
#
#   Rscript tools/attention_charts.R DAYS.csv OUT.svg SPAN
#
# DAYS.csv: day, kind, n (one row per Eastern day and kind).
suppressPackageStartupMessages({
  library(ggplot2)
  library(Cairo)
})

args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 3)
days <- read.csv(args[1], stringsAsFactors = FALSE)
days$group <- ifelse(days$kind == "a turn the user took", "Turns the user took", "Calls on the user")
days$kind <- factor(days$kind, levels = c("a command to run", "a push to the phone", "a turn the user took"))

# The dataviz skill's reference palette, light mode, as in tools/redone_charts.R.
SERIES <- c("a command to run" = "#2a78d6", "a push to the phone" = "#eb6834", "a turn the user took" = "#1baf7a")
SURFACE <- "#fcfcfb"; INK <- "#0b0b0b"; INK2 <- "#52514e"; GRID <- "#e4e3df"

p <- ggplot(days, aes(day, n, fill = kind)) +
  geom_col(width = 0.7) +
  facet_wrap(~group, ncol = 1, scales = "free_y") +
  scale_fill_manual(values = SERIES, name = NULL) +
  labs(title = "What the agents asked of the user, and the turns the user took",
       subtitle = paste0(args[3], ", Eastern days. Calls are a lower bound: a question put in prose leaves no row."),
       x = NULL, y = "occasions") +
  theme_minimal(base_size = 11, base_family = "Helvetica") +
  theme(plot.background = element_rect(fill = SURFACE, colour = NA),
        panel.grid.major.x = element_blank(), panel.grid.minor = element_blank(),
        panel.grid.major.y = element_line(colour = GRID, linewidth = 0.4),
        text = element_text(colour = INK2), plot.title = element_text(colour = INK, face = "bold"),
        strip.text = element_text(colour = INK, face = "bold", hjust = 0),
        plot.title.position = "plot", legend.position = "bottom", legend.text = element_text(colour = INK))
CairoSVG(args[2], width = 8, height = 5.5, bg = SURFACE)
print(p)
invisible(dev.off())
