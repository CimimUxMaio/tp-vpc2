# Makefile Help and Quick-Start Design

## Goal

Make the repository's Makefile the discoverable entry point for common setup
and video-tool workflows, with a matching README quick-start guide.

## Design

- Set `help` as the default Make target.
- Generate help from target comments and `##@` subgroup headings, so the
  descriptions remain next to their recipes.
- Group targets under Setup and Tools.
- Keep dependency setup (`uv sync`) and the capturador launch command.
- Add a frame-extraction target that accepts `VIDEO=...` and an optional
  `INTERVAL=...` in milliseconds, defaulting to 100.
- Update the English README with a quick start, examples for each target, and
  the configurable interval.

## Validation

- Running `make` should display all documented targets grouped by heading.
- Run Make's dry-run for each command path and ensure a missing video argument
  is reported clearly.
- Ensure the README examples agree with the Makefile interface.
