-- =====================================================================
-- Juris-Lab: Busca Semântica (Sprint 2)
-- PostgreSQL 16 + pgvector
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS vector;

-- Embeddings de decisões para busca semântica
CREATE TABLE IF NOT EXISTS decisao_embeddings (
    decisao_id  bigint PRIMARY KEY REFERENCES decisoes(id) ON DELETE CASCADE,
    modelo      text NOT NULL DEFAULT 'text-embedding-3-small',
    embedding   vector(1536) NOT NULL,
    criado_em   timestamptz NOT NULL DEFAULT now()
);

-- Índice HNSW para busca por similaridade de cosseno
CREATE INDEX IF NOT EXISTS idx_emb_hnsw
    ON decisao_embeddings USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

CREATE INDEX IF NOT EXISTS idx_emb_modelo ON decisao_embeddings(modelo);

-- Tabela de alertas de nova jurisprudência
CREATE TABLE IF NOT EXISTS alertas_jurisprudencia (
    id              bigserial PRIMARY KEY,
    usuario_id      bigint NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    consulta        text NOT NULL,
    filtros         jsonb NOT NULL DEFAULT '{}'::jsonb,
    canal           text NOT NULL DEFAULT 'email',
    contato         text NOT NULL,
    ativo           boolean NOT NULL DEFAULT true,
    ultima_execucao timestamptz,
    criado_em       timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_alertas_usuario ON alertas_jurisprudencia(usuario_id);
CREATE INDEX IF NOT EXISTS idx_alertas_ativo ON alertas_jurisprudencia(ativo);

-- Histórico de execuções de alerta
CREATE TABLE IF NOT EXISTS alerta_execucoes (
    id              bigserial PRIMARY KEY,
    alerta_id       bigint NOT NULL REFERENCES alertas_jurisprudencia(id) ON DELETE CASCADE,
    decisoes_novas  integer NOT NULL DEFAULT 0,
    executado_em    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_execucoes_alerta ON alerta_execucoes(alerta_id);
