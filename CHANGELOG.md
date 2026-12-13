# Changelog

## 0.2.2 - 2026-12-13

- `asrp validate`, `asrp fingerprint` and `asrp inspect` also accept
  `--target PATH`, the same spelling as `adrp`, so agents that use the ADRP
  form no longer fail.

## 0.2.1 - 2026-12-13

- Add `asrp new` to scaffold a draft Structure with an owner, repository
  component, blocking ISEE-runnable control gate, entry point, Evidence
  requirement, and a digest-pinned, shell-free gate script.
- Add `asrp activate`, the human step that writes an effective, fingerprinted
  copy of a reviewed draft.
- Direct agents to scaffold with the CLI instead of reading package source.

## 0.2.0 - 2026-12-10

- Compile all active Intent from an ADRP resolution for the same scope and
  time. Verify deliberate Structure pins without editing Structure records.

## 0.1.0 - 2026-10-02

- Define the ASRP Structure record and ISEE execution manifest.
- Add deterministic validation, fingerprinting, ADRP binding, resolution,
  graphing, artifact verification, and manifest compilation.
- Add a Copilot agent, five skills, examples, documentation, tests, and CI.
