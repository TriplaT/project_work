CREATE TABLE dipartimento (
    id SERIAL PRIMARY KEY,
    nome_reparto VARCHAR(50) NOT NULL UNIQUE,
    sede_legale VARCHAR(50),
    budget NUMERIC(12,2)
);

CREATE TABLE dipendente (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(50) NOT NULL,
    cognome VARCHAR(50) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    data_assunzione DATE,
    stipendio NUMERIC(10, 2),
    id_dipartimento INT REFERENCES dipartimento(id) ON DELETE CASCADE
);

CREATE TABLE prodotto (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    prezzo NUMERIC(10, 2) NOT NULL CHECK (prezzo >= 0),
    categoria VARCHAR(50) NOT NULL
);

CREATE TABLE vendita (
    id_transazione SERIAL PRIMARY KEY,
    id_prodotto INT REFERENCES prodotto(id) ON DELETE RESTRICT,
    id_dipendente INT REFERENCES dipendente(id) ON DELETE SET NULL,
    data_vendita TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    quantita INT DEFAULT 1 CHECK (quantita > 0)
);