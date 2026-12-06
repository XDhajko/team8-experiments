## How this team works

- For every change, work in this order. First write or extend an automated test that captures the new behaviour, and run it to see it fail. Before changing any non-test file, run the new test and confirm it fails. Then write the code that makes it pass. Then, with all tests passing, improve the structure of the code you touched without changing its behaviour, and run the tests again. Make no structural change until every test passes, and log only refactorings made after that point.
- The team keeps no design documents written ahead of the code. The code and its tests describe the system.
- After each change, add an entry to `docs/refactoring-log.md` naming the change request: either what you refactored and why, or "No refactoring needed because" followed by the reason.
