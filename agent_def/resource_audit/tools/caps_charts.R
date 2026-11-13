#!/usr/bin/env Rscript
# Draws the four charts of what the system uses against its caps (RES-U01 to RES-U06)
# from the tables tools/caps.py writes, with ggplot2, each as its own SVG through Cairo.
#
#   Rscript tools/caps_charts.R RUNS.csv SKILLS.csv MEMORY.svg CPU.svg TIME.svg SKILLS.svg SPAN SKILL_SPAN
#
# An empty path leaves that chart out, where tools/caps.py found too few records (RES-U08).
#
# RUNS.csv:   agent, job, name, kind, state, mem_req_gb, rss_gb, ceiling, cpus, cpu_used, elapsed_h, limit_h
# SKILLS.csv: skill, chars, loads, sized (already ranked)
suppressPackageStartupMessages({
  library(ggplot2)
  library(Cairo)
})

args <- commandArgs(trailingOnly = TRUE)
stopifnot(length(args) == 8)
runs <- read.csv(args[1], stringsAsFactors = FALSE)
skills <- read.csv(args[2], stringsAsFactors = FALSE)
span <- args[7]
skill_span <- args[8]

# The dataviz skill's reference palette, light mode: blue for runs under their cap, the
# critical status red (with its own shape and a legend label) for runs at it.
UNDER <- "#2a78d6"; AT <- "#e34948"; CAP <- "#0b0b0b"
SURFACE <- "#fcfcfb"; INK <- "#0b0b0b"; INK2 <- "#52514e"; GRID <- "#e4e3df"

base_theme <- theme_minimal(base_size = 11, base_family = "Helvetica") +
  theme(plot.background = element_rect(fill = SURFACE, colour = NA),
        panel.grid.minor = element_blank(),
        panel.grid.major = element_line(colour = GRID, linewidth = 0.4),
        text = element_text(colour = INK2), plot.title = element_text(colour = INK, face = "bold"),
        strip.text = element_text(colour = INK, face = "bold", hjust = 0),
        axis.text = element_text(colour = INK2),
        plot.title.position = "plot", legend.position = "top", legend.text = element_text(colour = INK))
mark_scale <- function(labels) list(
  scale_colour_manual(values = c(under = UNDER, at = AT), labels = labels, name = NULL, drop = FALSE),
  scale_shape_manual(values = c(under = 16, at = 4), labels = labels, name = NULL, drop = FALSE))

# Memory: one row per job name (spool / name), the request as a vertical bar, a mark per completed run.
draw_memory <- function(path) {
  d <- runs[runs$state == "COMPLETED" & !is.na(runs$rss_gb) & !is.na(runs$mem_req_gb), ]
  d$group <- paste(d$agent, "/", d$name)
  d$share <- d$rss_gb / d$mem_req_gb
  top <- tapply(d$share, d$group, max)
  d$group <- factor(d$group, levels = names(sort(top)))
  d$mark <- factor(ifelse(d$ceiling == "True", "at", "under"), levels = c("under", "at"))
  req <- unique(d[, c("group", "kind", "mem_req_gb")])
  g <- ggplot(d, aes(rss_gb, group)) +
    geom_point(data = req, aes(mem_req_gb, group), shape = 124, size = 5, stroke = 1.5, colour = CAP, inherit.aes = FALSE) +
    geom_point(aes(colour = mark, shape = mark), size = 2.2, alpha = 0.85) +
    mark_scale(c(under = "completed run, max RSS", at = "completed run at its request (the limit bound it)")) +
    scale_x_log10(breaks = c(0.1, 0.25, 0.5, 1, 2, 4, 8, 16, 32, 64), labels = function(x) paste0(x, "G")) +
    facet_grid(kind ~ ., scales = "free_y", space = "free_y") +
    labs(x = "memory, log scale (black bar: the job's request)", y = NULL,
         title = paste("Memory used against memory requested, completed runs,", span),
         subtitle = "One row per job name, ordered by the largest share of its request any run used; top rows are nearest their cap") +
    base_theme + theme(panel.grid.major.y = element_blank(), axis.text.y = element_text(size = 7),
                       strip.text.y = element_text(angle = 0))
  ggsave(path, g, device = CairoSVG, width = 11, height = 2.5 + 0.13 * nlevels(d$group), bg = SURFACE, limitsize = FALSE)
}

# CPU: per kind, one column per CPUs requested, the request as a horizontal line, a mark per completed run.
draw_cpu <- function(path) {
  d <- runs[runs$state == "COMPLETED" & !is.na(runs$cpu_used) & !is.na(runs$cpus), ]
  d$mark <- factor(ifelse(d$cpu_used > 0.8 * d$cpus, "at", "under"), levels = c("under", "at"))
  d$req <- factor(d$cpus, levels = sort(unique(d$cpus)))
  lines <- unique(d[, c("kind", "req", "cpus")])
  g <- ggplot(d, aes(req, cpu_used)) +
    geom_errorbar(data = lines, aes(x = req, ymin = cpus, ymax = cpus), width = 0.8, colour = CAP,
                  linewidth = 0.8, inherit.aes = FALSE) +
    geom_jitter(aes(colour = mark, shape = mark), width = 0.25, height = 0, size = 2, alpha = 0.8) +
    mark_scale(c(under = "completed run", at = "completed run above 80% of its CPUs")) +
    facet_wrap(~kind, nrow = 1, scales = "free_x") +
    scale_y_continuous(limits = c(0, NA), expand = expansion(mult = c(0, 0.05))) +
    labs(x = "CPUs requested", y = "cores used on average (cpu_time / elapsed)",
         title = paste("CPU used against CPUs requested, completed runs,", span),
         subtitle = "Black line: the CPUs the run requested") +
    base_theme + theme(panel.grid.major.x = element_blank())
  ggsave(path, g, device = CairoSVG, width = 11, height = 5.5, bg = SURFACE)
}

# Time: per kind, one column per time limit, the limit as a horizontal line, a mark per run.
draw_time <- function(path) {
  d <- runs[!is.na(runs$limit_h), ]
  d$mark <- factor(ifelse(d$state == "TIMEOUT", "at", "under"), levels = c("under", "at"))
  d$lim <- factor(sprintf("%gh", d$limit_h), levels = sprintf("%gh", sort(unique(d$limit_h))))
  d$elapsed_min <- pmax(d$elapsed_h * 60, 1 / 60)
  lines <- unique(d[, c("kind", "lim", "limit_h")])
  g <- ggplot(d, aes(lim, elapsed_min)) +
    geom_errorbar(data = lines, aes(x = lim, ymin = limit_h * 60, ymax = limit_h * 60), width = 0.8, colour = CAP,
                  linewidth = 0.8, inherit.aes = FALSE) +
    geom_jitter(aes(colour = mark, shape = mark), width = 0.25, height = 0, size = 2, alpha = 0.8) +
    mark_scale(c(under = "run that ended inside its limit", at = "run killed at its time limit")) +
    facet_wrap(~kind, nrow = 1, scales = "free_x") +
    scale_y_log10(breaks = c(1 / 6, 1, 10, 60, 240, 480, 960, 1440),
                  labels = c("10 s", "1 min", "10 min", "1 h", "4 h", "8 h", "16 h", "24 h")) +
    labs(x = "time limit requested", y = "elapsed, log scale",
         title = paste("Elapsed against the time limit, batch jobs in the spool,", span),
         subtitle = "Black line: the run's time limit. Interactive sessions outside the job system are not in view") +
    base_theme + theme(panel.grid.major.x = element_blank())
  ggsave(path, g, device = CairoSVG, width = 11, height = 5.5, bg = SURFACE)
}

# Skills: one ranked bar per skill, characters over every load in the rows.
draw_skills <- function(path) {
  d <- skills[skills$sized == "True", ]
  d$skill <- factor(d$skill, levels = rev(d$skill))
  d$text <- sprintf("%s (%d loads)", format(round(d$chars / 1000), big.mark = ","), d$loads)
  g <- ggplot(d, aes(chars / 1000, skill)) +
    geom_col(width = 0.65, fill = UNDER) +
    geom_text(aes(label = text), hjust = -0.08, size = 3.2, colour = INK2) +
    scale_x_continuous(expand = expansion(mult = c(0, 0.2)), labels = function(x) format(x, big.mark = ",")) +
    labs(x = "thousand characters of context loaded", y = NULL,
         title = paste("Context each skill cost, every load in the rows,", skill_span),
         subtitle = "Rows as written: a session listed under two agent names counts twice. Skills whose size the rows omit are left out") +
    base_theme + theme(panel.grid.major.y = element_blank(), axis.text.y = element_text(colour = INK))
  ggsave(path, g, device = CairoSVG, width = 11, height = 1.8 + 0.28 * nrow(d), bg = SURFACE)
}

if (nzchar(args[3])) draw_memory(args[3])
if (nzchar(args[4])) draw_cpu(args[4])
if (nzchar(args[5])) draw_time(args[5])
if (nzchar(args[6])) draw_skills(args[6])
