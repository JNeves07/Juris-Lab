-- =====================================================================
-- Juris-Lab: Schema de produção (Sprint 1 - Fundação & Paywall)
-- PostgreSQL 16
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS pg_trgm;
CREATE EXTENSION IF NOT EXISTS unaccent;

CREATE TEXT SEARCH CONFIGURATION pt_unaccent (COPY = portuguese);
ALTER TEXT SEARCH CONFIGURATION pt_unaccent
    ALTER MAPPING FOR hword, hword_part, word
    WITH unaccent, portuguese_stem;

-- ---------------------------------------------------------------------
-- Usuários e planos
-- ---------------------------------------------------------------------
CREATE TABLE usuarios (
    id              BIGSERIAL PRIMARY KEY,
    email           TEXT NOT NULL UNIQUE,
    senha_hash      TEXT NOT NULL,
    nome            TEXT NOT NULL,
    papel           TEXT NOT NULL DEFAULT 'aluno',
    plano           TEXT NOT NULL DEFAULT 'gratuito',
    cliente_stripe  TEXT,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now(),
    atualizado_em   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_usuarios_email ON usuarios(email);

-- ---------------------------------------------------------------------
-- Assinaturas (Stripe)
-- ---------------------------------------------------------------------
CREATE TABLE assinaturas (
    id              BIGSERIAL PRIMARY KEY,
    usuario_id      BIGINT NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    plano           TEXT NOT NULL,
    status          TEXT NOT NULL DEFAULT 'ativo',
    stripe_sub_id   TEXT UNIQUE,
    criado_em       TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_assinaturas_usuario ON assinaturas(usuario_id);
CREATE INDEX idx_assinaturas_stripe ON assinaturas(stripe_sub_id);

-- ---------------------------------------------------------------------
-- Tribunais (já existiam, mantidos para consistência)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS tribunais (
    id          smallserial PRIMARY KEY,
    sigla       text NOT NULL UNIQUE,
    nome        text NOT NULL,
    ramo        text NOT NULL,
    uf          char(2)
);

-- ---------------------------------------------------------------------
-- Decisões (schema existente, ajustado)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS decisoes (
    id                bigserial PRIMARY KEY,
    tribunal_id       smallint NOT NULL REFERENCES tribunais(id),
    orgao_julgador_id integer REFERENCES orgaos_julgadores(id),
    tipo              text NOT NULL DEFAULT 'acordao',
    numero_processo   text,
    numero_cnj        text,
    classe            text,
    relator           text,
    data_julgamento   date,
    data_publicacao   date,
    ementa            text,
    inteiro_teor      text,
    tese              text,
    legislacao_citada jsonb NOT NULL DEFAULT '[]'::jsonb,
    precedentes_citados jsonb NOT NULL DEFAULT '[]'::jsonb,
    status            text NOT NULL DEFAULT 'desconhecido',
    fonte             text NOT NULL,
    fonte_id          text NOT NULL,
    fonte_url         text,
    hash_conteudo     text NOT NULL,
    coletado_em       timestamptz NOT NULL DEFAULT now(),
    atualizado_em     timestamptz NOT NULL DEFAULT now(),

    busca tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('pt_unaccent'::regconfig, coalesce(ementa, '')), 'A') ||
        setweight(to_tsvector('pt_unaccent'::regconfig, coalesce(tese, '')),   'B') ||
        setweight(to_tsvector('pt_unaccent'::regconfig, left(coalesce(inteiro_teor, ''), 400000)), 'C')
    ) STORED,

    UNIQUE (fonte_id)
);

CREATE INDEX IF NOT EXISTS idx_decisoes_busca        ON decisoes USING gin (busca);
CREATE INDEX IF NOT EXISTS idx_decisoes_trgm         ON decisoes USING gin (ementa gin_trgm_ops);
CREATE INDEX IF NOT EXISTS idx_decisoes_cnj          ON decisoes (numero_cnj);
CREATE INDEX IF NOT EXISTS idx_decisoes_data         ON decisoes (data_publicacao DESC);
CREATE INDEX IF NOT EXISTS idx_decisoes_relator      ON decisoes USING gin (relator gin_trgm_ops);

-- ---------------------------------------------------------------------
-- Buscas salvas (para controle de quota gratuita)
-- ---------------------------------------------------------------------
CREATE TABLE buscas_salvas (
    id        serial PRIMARY KEY,
    usuario_id bigint NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nome      text NOT NULL,
    consulta  text NOT NULL,
    filtros   jsonb NOT NULL DEFAULT '{}'::jsonb,
    criada_em timestamptz NOT NULL DEFAULT now()
);

-- ---------------------------------------------------------------------
-- Pastas do usuário
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS pastas (
    id        serial PRIMARY KEY,
    usuario_id bigint NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nome      text NOT NULL,
    pai_id    integer REFERENCES pastas(id) ON DELETE CASCADE,
    criada_em timestamptz NOT NULL DEFAULT now(),
    UNIQUE (usuario_id, pai_id, nome)
);

CREATE INDEX IF NOT EXISTS idx_pastas_usuario ON pastas(usuario_id);

CREATE TABLE IF NOT EXISTS pasta_decisao (
    pasta_id   bigint NOT NULL REFERENCES pastas(id) ON DELETE CASCADE,
    decisao_id bigint NOT NULL REFERENCES decisoes(id) ON DELETE CASCADE,
    adicionado_em timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (pasta_id, decisao_id)
);

-- ---------------------------------------------------------------------
-- Tabelas existentes mantidas (favoritos, anotacoes, tags, relacoes, historico, coletas)
-- ---------------------------------------------------------------------
