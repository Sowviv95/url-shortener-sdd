# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a **Spec-Driven Development (SDD)** project for a URL shortener service. The project follows a multi-stage AI-assisted workflow where structured prompts drive the generation of specifications, architecture, code, tests, and reviews — rather than being a traditional application codebase.

## Repository Structure

- `prompts/` — YAML prompt templates that define each stage of the SDD pipeline:
  - `spec-writer.yaml` — Converts feature requests into structured specs (requirement IDs, Gherkin scenarios, API contracts)
  - `architect.yaml` — Generates architecture/design from specs
  - `code-reviewer.yaml` — Reviews generated code
  - `test-generator.yaml` — Generates test cases from specs
- `specs/` — Output YAML specifications (e.g., `url-shortener.yaml`)
- `docs/` — Supporting documents: `self-critique-log.md`, `traceability-matrix.md`
- `REPORT.md` — Final project report

## SDD Workflow

The prompt templates in `prompts/` form a pipeline. Each prompt has a defined `role`, `task`, `input_variables`, `output_schema`, and Jinja2-style `template`. The spec-writer prompt establishes the pattern:

1. **Spec Writer** — Takes a feature request → produces structured YAML spec with REQ IDs, acceptance criteria, Gherkin scenarios, API contract, and NFRs
2. **Architect** — Takes spec → produces architecture/design decisions
3. **Test Generator** — Takes spec → produces test cases
4. **Code Reviewer** — Reviews generated code against spec

Requirement IDs follow the format `REQ-SHORT-NNN`. Specs use SHALL/MUST language for formal requirements.

## Conventions

- Prompt templates use YAML format with Jinja2 template syntax (`{{ variable }}`)
- Specs and prompt outputs are YAML
- Documentation is Markdown
- The project tracks traceability from requirements through to tests via `docs/traceability-matrix.md`
