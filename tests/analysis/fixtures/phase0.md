# Design

| ID | Decision | Reason | Category |
| --- | --- | --- | --- |
| D1 | Keep Orders separate | Ownership | module boundary |
| D2 | Use a charge endpoint | Stable callers | public API |
| D3 | Use SQLite | Simplicity | storage |
| D4 | Use one service | Local operation | deployment |

| ID | Deferred decision | Trigger event |
| --- | --- | --- |
| L7 | Payment deployment | Payments must restart independently |
| L8 | Accounting storage | A08v |
