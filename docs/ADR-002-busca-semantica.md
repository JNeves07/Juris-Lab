# ADR-002: Busca Semântica com pgvector

## Contexto
O Juris-Lab utiliza busca full-text (tsvector + pg_trgm) que depende de overlap lexical. Advogados buscam por conceitos (ex: "erro médico") e não encontram decisões com sinônimos ("responsabilidade civil médica"). É necessário busca semântica.

## Decisão
Adicionar pgvector com índice HNSW para embeddings de decisões. Busca híbrida: full-text (pesos A/B/C) + semântica (cosine distance), fundidos por RRF (Reciprocal Rank Fusion).

## Arquitetura
- Tabela `decisao_embeddings` com `vector(1536)` (OpenAI text-embedding-3-small)
- Índice HNSW (m=16, ef_construction=64)
- Endpoint `POST /api/embeddings` para gerar embedding de uma decisão
- Serviço `buscar_hibrida` executa full-text + semântica e funde por RRF
- Tabelas `alertas_jurisprudencia` e `alerta_execucoes` para alertas de nova decisão

## Consequências
- Positivo: busca por conceito, não apenas por palavra exata; melhor recall para advogados
- Negativo: custo de embeddings (OpenAI API), índice HNSW consome memória RAM
- Mitigação: gerar embeddings sob demanda (endpoint explícito), não em lote automático
