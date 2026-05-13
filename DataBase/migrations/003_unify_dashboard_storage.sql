CREATE TABLE IF NOT EXISTS tag_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    Tag TEXT NOT NULL,
    Keyword TEXT NOT NULL,
    UNIQUE(Tag, Keyword)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_extracted_files_unique
ON extraced_files (Files);

CREATE UNIQUE INDEX IF NOT EXISTS idx_konto_unique
ON konto (Datum, Betrag_EUR, Raw_Text);

CREATE UNIQUE INDEX IF NOT EXISTS idx_ausgaben_unique
ON ausgaben (Datum, Betrag_EUR, Raw_Text, Tag, Subtag);
