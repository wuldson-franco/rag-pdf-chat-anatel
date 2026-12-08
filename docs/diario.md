# Diário do projeto

## Etapa 1: leitura e limpeza dos PDFs

- Fonte: documentos de PADO da ANATEL (PDFs com texto selecionável, sem necessidade de OCR).
- Problema: a extração com pypdf traz ligaduras (`ﬁ`), "ti" trocado por hífen
  (`Mul-mídia`, `prá-ca`), numeração quebrada em linhas e telefones de clientes.
- Solução: `src/extrair.py` limpa o texto por página, preservando o número da página
  para citar a fonte nas respostas.
- Decisão: telefones são mascarados como `[telefone]` antes de indexar (dado pessoal).
- Limite conhecido: tabelas saem como texto corrido; a regra do hífen é uma heurística.

## Etapa 2: divisão em trechos (chunking)

- Trechos de 800 caracteres com sobreposição de 120, cortando de preferência em
  parágrafo, depois em linha, depois em frase.
- Cada trecho guarda arquivo, página e número do processo, para citar a fonte.
- Trechos com menos de 40 caracteres são descartados (rodapés e sobras).
- Resultado no Informe nº 80/2026: 31 trechos, de 69 a 791 caracteres (média ~500).
- A ajustar: o tamanho dos trechos será revisto quando testarmos perguntas reais.

## Etapa 3: banco vetorial (Postgres + pgvector)

- Postgres 16 com a extensão pgvector, em container Docker (`docker-compose.yml`).
- Porta 5433 no computador para não colidir com outros Postgres locais.
- Extensão ativada com `CREATE EXTENSION vector` e conferida em `pg_extension`.
- Credenciais de estudo apenas locais; a conexão vai em `.env` (fora do Git).