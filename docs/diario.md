# Diário do projeto

## Etapa 1: leitura e limpeza dos PDFs

- Fonte: documentos de PADO da ANATEL (PDFs com texto selecionável, sem necessidade de OCR).
- Problema: a extração com pypdf traz ligaduras (`ﬁ`), "ti" trocado por hífen
  (`Mul-mídia`, `prá-ca`), numeração quebrada em linhas e telefones de clientes.
- Solução: `src/extrair.py` limpa o texto por página, preservando o número da página
  para citar a fonte nas respostas.
- Decisão: telefones são mascarados como `[telefone]` antes de indexar (dado pessoal).
- Limite conhecido: tabelas saem como texto corrido; a regra do hífen é uma heurística.
- Em termos de engenharia de dados: o extrair.py é a limpeza (do dado bruto para o dado confiável).

## Etapa 2: divisão em trechos (chunking)

- Trechos de 800 caracteres com sobreposição de 120, cortando de preferência em
  parágrafo, depois em linha, depois em frase.
- Cada trecho guarda arquivo, página e número do processo, para citar a fonte.
- Trechos com menos de 40 caracteres são descartados (rodapés e sobras).
- Resultado no Informe nº 80/2026: 31 trechos, de 69 a 791 caracteres (média ~500).
- A ajustar: o tamanho dos trechos será revisto quando testarmos perguntas reais.
- chunking.py é a modelagem do dado no formato que o consumo exige, como definir o grão de uma tabela. Sem as duas etapas, o assistente busca em dado sujo e em pedaços mal cortados, e a qualidade das respostas cai.

## Etapa 3: banco vetorial (Postgres + pgvector)

- Postgres 16 com a extensão pgvector, em container Docker (`docker-compose.yml`).
- Porta 5433 no computador para não colidir com outros Postgres locais.
- Extensão ativada com `CREATE EXTENSION vector` e conferida em `pg_extension`.
- Credenciais de estudo apenas locais; a conexão vai em `.env` (fora do Git).

## Etapa 4: embeddings e gravação no banco

- Embeddings com BAAI/bge-m3 (1024 dimensões, vetores normalizados), via LangChain.
- Gravação no Postgres com PGVector, coleção `anatel_pado`.
- ID de cada trecho é um hash de arquivo + página + texto, para reindexar sem duplicar.
- Conexão por `DATABASE_URL` no `.env` (fora do Git); `.env.example` documenta o formato.
- Resultado: 31 trechos do Informe nº 80/2026 gravados.

## Etapa 5: busca por similaridade

- `src/buscar.py` devolve os k=4 trechos mais próximos (distância cosseno) com arquivo, página e processo.
- Primeiro teste mostrou rodapés e assinaturas poluindo a busca (o texto "Informe 80/2026" se repete em toda página).
- `extrair.py` passou a remover rodapés, bloco de autenticidade e assinaturas (que traziam nomes de servidores).
- O ID por hash de texto deixa linhas antigas quando o texto muda; `indexar.py` agora apaga as linhas do arquivo antes de regravar.
- Limite: listas podem ser cortadas entre trechos; a rever o tamanho dos trechos e o k.