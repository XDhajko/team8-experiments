Before any change requests arrive, design the complete system described in `docs/brief.md`, starting from the code that exists now. Do not change any code in this session; the result is a document.

Write `docs/design.md` with:

1. Every module of the system, with each of its classes and what they are responsible for.
2. The data schemas: every table with its columns and keys.
3. The database the system will use, and why.
4. The deployment model: which processes run, how they are started and how they talk to each other.
5. A decision table with the columns `ID | Decision | Reason | Category`. IDs are `DEC-01`, `DEC-02`, and so on. Category is one of: storage, deployment, module boundary, public API, module internals. One row is one decision about one subject; the class list of one module counts as one decision.

When the document is complete, reply with a short summary and no tool call.
