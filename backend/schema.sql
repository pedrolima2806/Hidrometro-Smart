-- Horários são guardados como inteiros Unix (segundos, UTC).

-- Tabelas

CREATE TABLE IF NOT EXISTS locais (
    id    INTEGER PRIMARY KEY,
    nome  TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS medidores (
    id                TEXT PRIMARY KEY,                -- ex.: 'M01', o mesmo id que a ESP envia
    nome              TEXT NOT NULL,
    local_id          INTEGER NOT NULL REFERENCES locais (id),
    litros_por_volta  REAL NOT NULL CHECK (litros_por_volta > 0)
);

CREATE TABLE IF NOT EXISTS leituras (
    id           INTEGER PRIMARY KEY,
    medidor_id   TEXT NOT NULL REFERENCES medidores (id),
    ts           INTEGER NOT NULL,                     -- fim da medição (vem da ESP)
    seq          INTEGER NOT NULL,                     -- contador de envios da ESP
    pulsos       INTEGER NOT NULL CHECK (pulsos >= 0),
    rpm          REAL NOT NULL CHECK (rpm >= 0),
    vazao_lpm    REAL NOT NULL CHECK (vazao_lpm >= 0), -- calculada pelo backend
    recebida_em  INTEGER NOT NULL,                     -- quando chegou ao backend
    UNIQUE (medidor_id, ts, seq)                       -- a mesma leitura não entra duas vezes
);

CREATE TABLE IF NOT EXISTS alertas (
    id          INTEGER PRIMARY KEY,
    medidor_id  TEXT NOT NULL REFERENCES medidores (id),
    tipo        TEXT NOT NULL CHECK (tipo IN ('fluxo-anormal', 'sem-sinal')),
    mensagem    TEXT NOT NULL,
    inicio      INTEGER NOT NULL,
    fim         INTEGER,                               -- NULL = em andamento
    CHECK (fim IS NULL OR fim >= inicio)
);

--  Índices 

-- Histórico das últimas 2 h e última leitura de cada medidor.
CREATE INDEX IF NOT EXISTS idx_leituras_ts ON leituras (ts);
CREATE INDEX IF NOT EXISTS idx_leituras_medidor_ts ON leituras (medidor_id, ts);

-- No máximo um alerta em andamento de cada tipo por medidor.
CREATE UNIQUE INDEX IF NOT EXISTS idx_alerta_aberto
    ON alertas (medidor_id, tipo) WHERE fim IS NULL;

--  Dados iniciais 

INSERT OR IGNORE INTO locais (id, nome) VALUES
    (1, 'Torre 1 - subsolo'),
    (2, 'Torre 2 - subsolo'),
    (3, 'Área de lazer'),
    (4, 'Entrada principal');

-- litros_por_volta = 0.13 é provisório: o valor real vem da calibração da hélice (M1).
INSERT OR IGNORE INTO medidores (id, nome, local_id, litros_por_volta) VALUES
    ('M01', 'Bloco A', 1, 0.13),
    ('M02', 'Bloco B', 2, 0.13),
    ('M03', 'Piscina', 3, 0.13),
    ('M04', 'Jardim',  4, 0.13);

-- Chave de cada ESP. Só o hash fica no banco; a chave em si é mostrada uma vez, ao ser criada.
CREATE TABLE IF NOT EXISTS dispositivos (
    medidor_id  TEXT PRIMARY KEY REFERENCES medidores (id),
    token_hash  TEXT NOT NULL UNIQUE,
    criado_em   INTEGER NOT NULL
);

-- Pessoas que acessam o site. A senha nunca é guardada, só o hash dela.
CREATE TABLE IF NOT EXISTS usuarios (
    id          INTEGER PRIMARY KEY,
    email       TEXT NOT NULL UNIQUE COLLATE NOCASE,
    nome        TEXT NOT NULL,
    senha_hash  TEXT NOT NULL,
    ativo       INTEGER NOT NULL DEFAULT 1 CHECK (ativo IN (0, 1))
);

-- Sessões abertas no login. O navegador guarda a chave num cookie; o banco guarda o hash.
CREATE TABLE IF NOT EXISTS sessoes (
    token_hash  TEXT PRIMARY KEY,
    usuario_id  INTEGER NOT NULL REFERENCES usuarios (id) ON DELETE CASCADE,
    expira_em   INTEGER NOT NULL
);