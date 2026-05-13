-- Historical sample data for year-over-year nebenkosten comparison charts.
-- Idempotent inserts; does not overwrite existing rows.

INSERT INTO nebenkosten_types (Position, Umlegbar)
SELECT 'Grundsteuer', 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_types WHERE Position = 'Grundsteuer' AND Umlegbar = 1
);

INSERT INTO nebenkosten_types (Position, Umlegbar)
SELECT 'Wasser/Abwasser', 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_types WHERE Position = 'Wasser/Abwasser' AND Umlegbar = 1
);

INSERT INTO nebenkosten_types (Position, Umlegbar)
SELECT 'Hausreinigung', 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_types WHERE Position = 'Hausreinigung' AND Umlegbar = 1
);

INSERT INTO nebenkosten_types (Position, Umlegbar)
SELECT 'Verwaltergebuehr', 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_types WHERE Position = 'Verwaltergebuehr' AND Umlegbar = 0
);

INSERT INTO nebenkosten_types (Position, Umlegbar)
SELECT 'Instandhaltung', 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_types WHERE Position = 'Instandhaltung' AND Umlegbar = 0
);

-- Year 2022
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Grundsteuer', 360.00, 2022, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Grundsteuer' AND Jahr = 2022 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Wasser/Abwasser', 310.00, 2022, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Wasser/Abwasser' AND Jahr = 2022 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Hausreinigung', 190.00, 2022, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Hausreinigung' AND Jahr = 2022 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Verwaltergebuehr', 140.00, 2022, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Verwaltergebuehr' AND Jahr = 2022 AND Umlegbar = 0
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Instandhaltung', 210.00, 2022, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Instandhaltung' AND Jahr = 2022 AND Umlegbar = 0
);

-- Year 2023
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Grundsteuer', 385.00, 2023, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Grundsteuer' AND Jahr = 2023 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Wasser/Abwasser', 330.00, 2023, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Wasser/Abwasser' AND Jahr = 2023 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Hausreinigung', 210.00, 2023, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Hausreinigung' AND Jahr = 2023 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Verwaltergebuehr', 155.00, 2023, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Verwaltergebuehr' AND Jahr = 2023 AND Umlegbar = 0
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Instandhaltung', 235.00, 2023, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Instandhaltung' AND Jahr = 2023 AND Umlegbar = 0
);

-- Year 2024
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Grundsteuer', 405.00, 2024, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Grundsteuer' AND Jahr = 2024 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Wasser/Abwasser', 345.00, 2024, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Wasser/Abwasser' AND Jahr = 2024 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Hausreinigung', 225.00, 2024, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Hausreinigung' AND Jahr = 2024 AND Umlegbar = 1
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Verwaltergebuehr', 170.00, 2024, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Verwaltergebuehr' AND Jahr = 2024 AND Umlegbar = 0
);
INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Instandhaltung', 250.00, 2024, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Instandhaltung' AND Jahr = 2024 AND Umlegbar = 0
);
