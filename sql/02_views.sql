CREATE OR REPLACE VIEW vw_fotografia_reparti AS
SELECT
    d.id AS id_dipartimento,
    d.nome_reparto AS reparto,
    COUNT(e.id) AS n_dipendenti,
    ROUND(AVG(e.stipendio), 2) AS stipendio_medio,
    ROUND(AVG(EXTRACT(EPOCH FROM AGE(CURRENT_DATE, e.data_assunzione)) / (365.25 * 86400))::NUMERIC, 1) AS anzianita_media
FROM dipartimento d
LEFT JOIN dipendente e ON d.id = e.id_dipartimento
GROUP BY d.id, d.nome_reparto;

CREATE OR REPLACE VIEW vw_trend_assunzioni AS
SELECT
    EXTRACT(YEAR FROM data_assunzione)::INT AS anno,
    COUNT(*) AS n_assunzioni
FROM dipendente
WHERE data_assunzione IS NOT NULL
GROUP BY EXTRACT(YEAR FROM data_assunzione)
ORDER BY anno;

CREATE OR REPLACE VIEW vw_fasce_stipendio AS
SELECT
    e.id AS id_dipendente,
    e.nome,
    e.cognome,
    COALESCE(d.nome_reparto, 'Non assegnato') AS reparto,
    e.stipendio,
    CASE
        WHEN e.stipendio < 0.8 * (SELECT AVG(stipendio) FROM dipendente) THEN 'Bassa'
        WHEN e.stipendio <= 1.2 * (SELECT AVG(stipendio) FROM dipendente) THEN 'Media'
        ELSE 'Alta'
    END AS fascia_stipendio
FROM dipendente e
LEFT JOIN dipartimento d ON d.id = e.id_dipartimento;