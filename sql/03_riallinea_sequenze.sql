SELECT setval(pg_get_serial_sequence('dipartimento', 'id'),
              COALESCE((SELECT MAX(id) FROM dipartimento), 0) + 1, false);

SELECT setval(pg_get_serial_sequence('dipendente', 'id'),
              COALESCE((SELECT MAX(id) FROM dipendente), 0) + 1, false);

SELECT setval(pg_get_serial_sequence('prodotto', 'id'),
              COALESCE((SELECT MAX(id) FROM prodotto), 0) + 1, false);

SELECT setval(pg_get_serial_sequence('vendita', 'id_transazione'),
              COALESCE((SELECT MAX(id_transazione) FROM vendita), 0) + 1, false);