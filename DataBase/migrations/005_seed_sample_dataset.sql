-- Demo dataset for UI testing.
-- This migration is idempotent and does not delete existing rows.

INSERT OR IGNORE INTO extraced_files (Files) VALUES
('Kontoauszuege/2025-01.pdf'),
('Kontoauszuege/2025-02.pdf'),
('Kontoauszuege/2025-03.pdf');

INSERT OR IGNORE INTO konto (Raw_Text, Betrag_EUR, Datum) VALUES
('Kontostand am 31.01.2025', 5200.00, '2025-01-31'),
('Kontostand am 28.02.2025', 5480.00, '2025-02-28'),
('Kontostand am 31.03.2025', 5620.00, '2025-03-31'),
('Kontostand am 30.04.2025', 5340.00, '2025-04-30'),
('Kontostand am 31.05.2025', 5710.00, '2025-05-31'),
('Kontostand am 30.06.2025', 5890.00, '2025-06-30'),
('Kontostand am 31.07.2025', 6030.00, '2025-07-31'),
('Kontostand am 31.08.2025', 5770.00, '2025-08-31'),
('Kontostand am 30.09.2025', 6120.00, '2025-09-30'),
('Kontostand am 31.10.2025', 6310.00, '2025-10-31'),
('Kontostand am 30.11.2025', 6190.00, '2025-11-30'),
('Kontostand am 31.12.2025', 6480.00, '2025-12-31'),
('Kontostand am 31.01.2026', 6670.00, '2026-01-31'),
('Kontostand am 28.02.2026', 6840.00, '2026-02-28'),
('Kontostand am 31.03.2026', 7010.00, '2026-03-31'),
('Kontostand am 30.04.2026', 7180.00, '2026-04-30');

INSERT OR IGNORE INTO ausgaben (Raw_Text, Betrag_EUR, Datum, Tag, Subtag) VALUES
('Lohn/Gehalt April', 3200.00, '2025-04-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete April', -780.00, '2025-04-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld April', -220.00, '2025-04-04', 'Wohnung', 'WEG Am Silbersegen'),
('EDEKA Einkauf April', -126.40, '2025-04-06', 'Lifestyle', 'EDEKA'),
('SPOTIFY Premium April', -10.99, '2025-04-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe April', -92.00, '2025-04-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace April', -44.90, '2025-04-10', 'Sonstiges', 'AMAZON'),
('Mytholon Einkauf April', -63.50, '2025-04-13', 'Hobby', 'Mytholon'),

('Lohn/Gehalt Mai', 3200.00, '2025-05-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Mai', -780.00, '2025-05-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Mai', -220.00, '2025-05-04', 'Wohnung', 'WEG Am Silbersegen'),
('REWE Einkauf Mai', -118.20, '2025-05-06', 'Lifestyle', 'REWE'),
('NETFLIX SERVICES Mai', -17.99, '2025-05-07', 'Abo', 'NETFLIX SERVICES'),
('SIGNAL IDUNA Gruppe Mai', -92.00, '2025-05-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Mai', -29.99, '2025-05-10', 'Sonstiges', 'AMAZON'),
('Ritterladen Mai', -48.00, '2025-05-13', 'Hobby', 'Ritterladen'),

('Lohn/Gehalt Juni', 3200.00, '2025-06-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Juni', -780.00, '2025-06-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Juni', -220.00, '2025-06-04', 'Wohnung', 'WEG Am Silbersegen'),
('LIDL Einkauf Juni', -109.35, '2025-06-06', 'Lifestyle', 'LIDL'),
('SPOTIFY Premium Juni', -10.99, '2025-06-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe Juni', -92.00, '2025-06-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Juni', -73.49, '2025-06-10', 'Sonstiges', 'AMAZON'),
('Item Star Juni', -35.90, '2025-06-13', 'Hobby', 'Item Star'),

('Lohn/Gehalt Juli', 3250.00, '2025-07-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Juli', -790.00, '2025-07-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Juli', -225.00, '2025-07-04', 'Wohnung', 'WEG Am Silbersegen'),
('NETTO Einkauf Juli', -121.10, '2025-07-06', 'Lifestyle', 'NETTO'),
('NETFLIX SERVICES Juli', -17.99, '2025-07-07', 'Abo', 'NETFLIX SERVICES'),
('SIGNAL IDUNA Gruppe Juli', -92.00, '2025-07-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Juli', -26.90, '2025-07-10', 'Sonstiges', 'AMAZON'),
('Sammelkartenmarkt Juli', -57.00, '2025-07-13', 'Hobby', 'Sammelkartenmarkt'),

('Lohn/Gehalt August', 3250.00, '2025-08-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete August', -790.00, '2025-08-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld August', -225.00, '2025-08-04', 'Wohnung', 'WEG Am Silbersegen'),
('ALDI Einkauf August', -115.90, '2025-08-06', 'Lifestyle', 'ALDI'),
('SPOTIFY Premium August', -10.99, '2025-08-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe August', -92.00, '2025-08-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace August', -39.90, '2025-08-10', 'Sonstiges', 'AMAZON'),
('Gisbert Hiller August', -42.00, '2025-08-13', 'Hobby', 'Gisbert Hiller'),

('Lohn/Gehalt September', 3250.00, '2025-09-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete September', -790.00, '2025-09-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld September', -225.00, '2025-09-04', 'Wohnung', 'WEG Am Silbersegen'),
('EDEKA Einkauf September', -132.10, '2025-09-06', 'Lifestyle', 'EDEKA'),
('NETFLIX SERVICES September', -17.99, '2025-09-07', 'Abo', 'NETFLIX SERVICES'),
('SIGNAL IDUNA Gruppe September', -92.00, '2025-09-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace September', -24.90, '2025-09-10', 'Sonstiges', 'AMAZON'),
('Ritterladen September', -31.50, '2025-09-13', 'Hobby', 'Ritterladen'),

('Lohn/Gehalt Oktober', 3300.00, '2025-10-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Oktober', -810.00, '2025-10-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Oktober', -230.00, '2025-10-04', 'Wohnung', 'WEG Am Silbersegen'),
('REWE Einkauf Oktober', -127.75, '2025-10-06', 'Lifestyle', 'REWE'),
('SPOTIFY Premium Oktober', -10.99, '2025-10-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe Oktober', -92.00, '2025-10-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Oktober', -84.99, '2025-10-10', 'Sonstiges', 'AMAZON'),
('Mytholon Oktober', -69.00, '2025-10-13', 'Hobby', 'Mytholon'),

('Lohn/Gehalt November', 3300.00, '2025-11-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete November', -810.00, '2025-11-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld November', -230.00, '2025-11-04', 'Wohnung', 'WEG Am Silbersegen'),
('LIDL Einkauf November', -119.25, '2025-11-06', 'Lifestyle', 'LIDL'),
('NETFLIX SERVICES November', -17.99, '2025-11-07', 'Abo', 'NETFLIX SERVICES'),
('SIGNAL IDUNA Gruppe November', -92.00, '2025-11-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace November', -58.40, '2025-11-10', 'Sonstiges', 'AMAZON'),
('Sammelkartenmarkt November', -46.20, '2025-11-13', 'Hobby', 'Sammelkartenmarkt'),

('Lohn/Gehalt Dezember', 3400.00, '2025-12-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Dezember', -820.00, '2025-12-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Dezember', -235.00, '2025-12-04', 'Wohnung', 'WEG Am Silbersegen'),
('ALDI Einkauf Dezember', -141.30, '2025-12-06', 'Lifestyle', 'ALDI'),
('SPOTIFY Premium Dezember', -10.99, '2025-12-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe Dezember', -92.00, '2025-12-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Dezember', -97.70, '2025-12-10', 'Sonstiges', 'AMAZON'),
('Item Star Dezember', -52.80, '2025-12-13', 'Hobby', 'Item Star'),

('Lohn/Gehalt Januar', 3400.00, '2026-01-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Januar', -820.00, '2026-01-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Januar', -235.00, '2026-01-04', 'Wohnung', 'WEG Am Silbersegen'),
('EDEKA Einkauf Januar', -122.85, '2026-01-06', 'Lifestyle', 'EDEKA'),
('NETFLIX SERVICES Januar', -17.99, '2026-01-07', 'Abo', 'NETFLIX SERVICES'),
('SIGNAL IDUNA Gruppe Januar', -92.00, '2026-01-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Januar', -33.30, '2026-01-10', 'Sonstiges', 'AMAZON'),
('Ritterladen Januar', -41.75, '2026-01-13', 'Hobby', 'Ritterladen'),

('Lohn/Gehalt Februar', 3400.00, '2026-02-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Februar', -820.00, '2026-02-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Februar', -235.00, '2026-02-04', 'Wohnung', 'WEG Am Silbersegen'),
('REWE Einkauf Februar', -130.40, '2026-02-06', 'Lifestyle', 'REWE'),
('SPOTIFY Premium Februar', -10.99, '2026-02-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe Februar', -92.00, '2026-02-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Februar', -46.90, '2026-02-10', 'Sonstiges', 'AMAZON'),
('Mytholon Februar', -59.20, '2026-02-13', 'Hobby', 'Mytholon'),

('Lohn/Gehalt Maerz', 3450.00, '2026-03-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete Maerz', -830.00, '2026-03-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld Maerz', -240.00, '2026-03-04', 'Wohnung', 'WEG Am Silbersegen'),
('NETTO Einkauf Maerz', -117.60, '2026-03-06', 'Lifestyle', 'NETTO'),
('NETFLIX SERVICES Maerz', -17.99, '2026-03-07', 'Abo', 'NETFLIX SERVICES'),
('SIGNAL IDUNA Gruppe Maerz', -92.00, '2026-03-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace Maerz', -27.40, '2026-03-10', 'Sonstiges', 'AMAZON'),
('Gisbert Hiller Maerz', -38.50, '2026-03-13', 'Hobby', 'Gisbert Hiller'),

('Lohn/Gehalt April 2026', 3450.00, '2026-04-01', 'Gehalt', 'Lohn/Gehalt'),
('Patrick Epkes Miete April 2026', -830.00, '2026-04-03', 'Miete', 'Patrick Epkes Miete'),
('WEG Am Silbersegen Hausgeld April 2026', -240.00, '2026-04-04', 'Wohnung', 'WEG Am Silbersegen'),
('ALDI Einkauf April 2026', -128.20, '2026-04-06', 'Lifestyle', 'ALDI'),
('SPOTIFY Premium April 2026', -10.99, '2026-04-07', 'Abo', 'SPOTIFY'),
('SIGNAL IDUNA Gruppe April 2026', -92.00, '2026-04-09', 'Versicherung', 'SIGNAL IDUNA Gruppe'),
('AMAZON Marketplace April 2026', -54.10, '2026-04-10', 'Sonstiges', 'AMAZON'),
('Sammelkartenmarkt April 2026', -61.90, '2026-04-13', 'Hobby', 'Sammelkartenmarkt');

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

INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Grundsteuer', 420.00, 2025, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Grundsteuer' AND Jahr = 2025 AND Umlegbar = 1
);

INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Wasser/Abwasser', 360.00, 2025, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Wasser/Abwasser' AND Jahr = 2025 AND Umlegbar = 1
);

INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Hausreinigung', 240.00, 2025, 1
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Hausreinigung' AND Jahr = 2025 AND Umlegbar = 1
);

INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Verwaltergebuehr', 180.00, 2025, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Verwaltergebuehr' AND Jahr = 2025 AND Umlegbar = 0
);

INSERT INTO nebenkosten_umlage (Position, Betrag_EUR, Jahr, Umlegbar)
SELECT 'Instandhaltung', 260.00, 2025, 0
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_umlage WHERE Position = 'Instandhaltung' AND Jahr = 2025 AND Umlegbar = 0
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Januar', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Januar' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Februar', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Februar' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'März', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'März' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'April', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'April' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Mai', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Mai' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Juni', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Juni' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Juli', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Juli' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'August', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'August' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'September', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'September' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Oktober', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Oktober' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'November', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'November' AND Jahr = 2025
);

INSERT INTO nebenkosten_zahlung (Monat, Miete, Nebenkosten, Hausgeld, Jahr)
SELECT 'Dezember', 780.00, 150.00, 220.00, 2025
WHERE NOT EXISTS (
    SELECT 1 FROM nebenkosten_zahlung WHERE Monat = 'Dezember' AND Jahr = 2025
);
