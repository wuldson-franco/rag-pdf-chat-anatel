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
- Resultado após a limpeza: 26 trechos; rodapés sumiram da busca; pergunta sobre a proposta retorna o trecho do Assunto em 1º.
- Limites vistos: lista de referências cortada entre trechos (2.1 ficou de fora) e "valor total" exige somar valores de trechos diferentes. Tratar na geração (Etapa 6) e na avaliação com perguntas de resposta conhecida.

## Etapa 6: geração

- `src/llm.py` escolhe o provedor pelo `.env` (Claude ou Ollama), então trocar de modelo não mexe no código.
- `src/responder.py` monta o prompt com os 6 trechos mais próximos e regras: só usar os trechos, citar [arquivo, p. N], recusar quando não achar.
- qwen3:4b é um modelo que raciocina; travou em CPU e vazou `</think>`. Troquei por qwen3:4b-instruct. Mantive `limpar_raciocinio` como segurança.
- k=6 resolveu a lista de referências cortada (2.1 entrou).
- Recusa funcionou (Copa de 2022). Limite: o 4B resumiu a "proposta" com um só valor e somou um total que pode estar incompleto. Comparar com Claude e tratar na avaliação.

## Etapa 7: avaliação

- `avaliacao/perguntas.json`: 24 perguntas (20 com resposta, 4 de recusa) com a evidência esperada nos trechos.
- `src/avaliar.py` mede busca (evidência nos k trechos) e resposta (palavras esperadas, "Não encontrei" nas recusas); `src/diagnostico.py` mostra em que posição do ranking está cada evidência.
- Chunks de 800/120, só busca: k=4 13/20, k=6 16/20, k=8 18/20. Com 26 trechos, k=8 cobre 1/3 do documento, então esse número não vale para os 104 PDFs.
- Falhas em todos os k: #7 (lista cortada entre trechos, evidência na posição 12) e #16 (tabela de conclusão, posição 9). Candidatos: chunking que preserve listas, busca híbrida, reranker.
- Avaliação completa com qwen3:4b-instruct (Ollama), k=6: busca 16/20, resposta 17/24 (18/24 após corrigir "inc. IV" no teste). Recusas 4/4, sem respostas inventadas.
- Erros de busca (#7, #14, #19): o modelo recusou ou respondeu parcial, de forma fiel. Erros de geração (#1, #11): o trecho estava no contexto e o modelo de 4B não usou.
- Próximo: reranker para melhorar a busca; depois modelo maior se a geração continuar fraca.
- Diagnóstico: no #1 a evidência está na posição 1 e o modelo ainda recusa (limite do modelo de 4B). No #11 a evidência está na posição 5, no fim do contexto, e o modelo recusa; candidato a reranker.
- #1 acerta com k=1 e k=3 e erra com k=6: o ruído do contexto atrapalha o Qwen 4B mesmo com a evidência em 1º lugar. Isso indica retrieval mais seletivo (reranker) em vez de mandar mais trechos.
- Decisão: não adicionar reranker agora (RAM/CPU limitadas para mais um modelo). Fica como melhoria futura. Estado atual com qwen3:4b-instruct, k=6: busca 16/20, resposta 18/24 aproximado. Limites conhecidos: listas cortadas entre trechos (#7), conclusão e IGP-DI fora do top 6 (#14, #19), recusas indevidas do modelo de 4B (#1, #11).

## Etapa 8: interface Streamlit

- `src/app.py`: chat sobre `responder()`, com slider de k, provedor/modelo lidos do `.env` e os trechos usados num bloco recolhível (arquivo, página, distância, texto).
- `$` escapado: o Streamlit lê `$...$` como fórmula e quebrava os valores em R$.
- Limite: cada pergunta é independente, sem memória da conversa.

## Encerramento do Projeto 1

- Pipeline completo: extração, trechos, embeddings BGE-M3, pgvector, busca, geração com citação, interface Streamlit e avaliação com 24 perguntas.
- Estado medido (Qwen3-4B-Instruct, k=6): busca 16/20, resposta 17/24 (18/24 com o critério do #10 corrigido), recusas 4/4.
- Fora do escopo por ora: reranker (memória), indexação dos 104 PDFs, memória de conversa.
- Aprendizados: limpar o texto antes de indexar pesa mais que ajustar parâmetros; avaliar com números evita ajustar no olho; modelo de 4B recusa demais com muito contexto.