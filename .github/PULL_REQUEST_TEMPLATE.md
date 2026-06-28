# Pull Request

**Related issues**: (link with "Closes #xx" or "Implements part of #1")

## Summary
Brief description of changes. What part of the DEVELOPMENT_LOOP.md inner loop or phase does this advance?

## Changes
- Bullet list of key files / decisions.

## Testing & Validation
- [ ] `docker compose up --build` succeeds and services are healthy
- [ ] Manual MVP flow tested on Copperbelt demo (or real AOI): create project/AOI → run → map shows deposits + heatmap/probability + ranked targets → exports work
- [ ] Geological sanity check: higher prospectivity near known Copperbelt deposits/structures (describe)
- [ ] Lint/type/test: `ruff check .`, `mypy ...`, `pytest`
- [ ] (For UI) Screenshots or Loom attached (60-90s recommended for viz changes)

## Checklist (from DEVELOPMENT_LOOP.md)
- [ ] Backend / AI logic implemented first (if applicable)
- [ ] Code quality (ruff clean, mypy, docstrings)
- [ ] README / docs / loop doc updated if needed
- [ ] Tests added/updated
- [ ] Issue linked in description

## Screenshots / Demo
(Attach or link Loom / images for map, reports, etc.)

## Notes for Reviewer
Any gotchas, follow-ups, or Phase X considerations?

Ready for merge to `main` (always deployable).
