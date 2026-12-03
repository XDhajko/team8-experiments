## How this team works

- `docs/architecture.md` was written before the first change. It fixes the domain model, the boundaries between modules, the public API each module offers to the others, and the shared vocabulary. Keep those boundaries and public APIs. Inside a module, implement however you see fit.
- `docs/architecture.md` also lists deferred decisions, each with the event that should trigger it. Do not make a deferred decision before its trigger event happens. When a change brings a trigger event, make that decision then, and write a short decision record in `docs/decisions/` (one Markdown file per decision) that names the deferred decision's ID, the decision taken and the reason.
- When a change needs a new or different public API between modules, write a decision record in `docs/decisions/` for that as well.
