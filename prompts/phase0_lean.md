Before any change requests arrive, set down the stable structure of the system described in `docs/brief.md`, starting from the code that exists now. Do not change any code in this session; the result is a document.

Write `docs/architecture.md` with:

1. The domain model: the main concepts and how they relate.
2. The module boundaries: which module owns which concepts and data.
3. The public API of each module: the operations other modules may call.
4. The shared vocabulary: a short glossary of the terms everyone uses.
5. A decision table with the columns `ID | Decision | Reason | Category` for the decisions you take now. IDs are `DEC-01`, `DEC-02`, and so on. Category is one of: module boundary, public API.
6. A table of deferred decisions with the columns `ID | Decision | Trigger event`. IDs are `DEF-01`, `DEF-02`, and so on. The trigger event is the business event that will force the decision.

Do not decide the database technology, the deployment model or the internals of any module. Where one of them will need deciding later, list it as a deferred decision. Where the existing code already uses a technology or way of running, it stays the current default until the deferred decision is made.

When the document is complete, reply with a short summary and no tool call.
