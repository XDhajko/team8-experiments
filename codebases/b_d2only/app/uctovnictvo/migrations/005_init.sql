CREATE TABLE IF NOT EXISTS accounting_entries (
    id INTEGER PRIMARY KEY,
    reference TEXT NOT NULL UNIQUE,
    amount_cents INTEGER NOT NULL,
    currency TEXT NOT NULL,
    booked_at TEXT NOT NULL
);
