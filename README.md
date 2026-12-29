# RAG sobre PADOs da Anatel

Sistema de perguntas e respostas sobre PDFs de **Procedimentos para Apuração de Descumprimento de Obrigações (Pado)** da Anatel. Cada resposta é gerada **só com trechos dos documentos** e cita arquivo e página. Quando a informação não está nos trechos, o sistema recusa em vez de inventar.

Roda **100% local e open source**: banco vetorial em Postgres, embeddings BGE-M3 e LLM Qwen via Ollama. O provedor do LLM é configurável (Ollama ou Claude) por variável de ambiente.

## Como funciona

![Arquitetura do pipeline](docs/arquitetura.gif)

![Tela do aplicativo](docs/streamilt1.png)
![Tela da conversa](docs/streamilt2.png)
![Tela da conversa2](docs/streamilt2.2.png)
![Tela da conversa errada](docs/streamilt3.png)

Versão interativa: **[wuldson-franco.github.io/rag-pdf-chat-anatel](https://wuldson-franco.github.io/rag-pdf-chat-anatel/)**

1. **Extração:** o texto de cada página é lido do PDF e limpo (rodapés repetidos, assinaturas eletrônicas, ligaduras quebradas, telefones mascarados).
2. **Divisão em trechos:** o texto é cortado em trechos de ~800 caracteres com sobreposição de 120, guardando arquivo, página e número do processo.
3. **Embeddings:** cada trecho vira um vetor com o modelo `BAAI/bge-m3` (1024 dimensões).
4. **Banco vetorial:** os vetores ficam no Postgres com a extensão pgvector.
5. **Busca:** a pergunta vira um vetor e os `k` trechos mais próximos (distância cosseno) são recuperados.
6. **Geração:** o LLM recebe os trechos e responde seguindo regras fixas: usar só os trechos, citar `[arquivo, p. N]`, recusar quando não achar.
7. **Interface:** chat em Streamlit com os trechos usados visíveis, para conferir cada resposta.

## Tecnologias

| Camada | Escolha |
|---|---|
| Orquestração | LangChain |
| Banco vetorial | PostgreSQL 16 + pgvector (Docker) |
| Embeddings | BAAI/bge-m3 (sentence-transformers) |
| LLM | Qwen3-4B-Instruct via Ollama (padrão) ou Claude (opcional) |
| Interface | Streamlit |
| Linguagem | Python 3.11 |

## Como rodar

Pré-requisitos: Python 3.11, Docker Desktop e [Ollama](https://ollama.com).

```bash
git clone https://github.com/wuldson-franco/rag-pdf-chat-anatel.git
cd rag-pdf-chat-anatel

python -m venv .venv
source .venv/Scripts/activate        # Windows (Git Bash). No PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env                 # ajuste os valores se precisar
docker compose up -d                 # sobe o Postgres com pgvector

ollama pull qwen3:4b-instruct        # baixa o modelo (uns 2,5 GB)
```

Coloque os PDFs na pasta `dados/` (ela não é versionada) e indexe:

```bash
python src/indexar.py dados
```

Depois, abra a interface:

```bash
streamlit run src/app.py
```

Para perguntar pelo terminal, sem interface:

```bash
python src/responder.py "Qual a proposta do Informe nº 80/2026?"
```

### Configuração (`.env`)

| Variável | Para que serve |
|---|---|
| `DATABASE_URL` | Conexão com o Postgres, ex.: `postgresql+psycopg://rag:rag@localhost:5433/anatel` |
| `LLM_PROVEDOR` | `ollama` ou `claude` |
| `LLM_MODELO` | Nome do modelo (ex.: `qwen3:4b-instruct`) |
| `OLLAMA_URL` | Endereço do Ollama (padrão `http://localhost:11434`) |
| `ANTHROPIC_API_KEY` | Só se usar `LLM_PROVEDOR=claude` |

Trocar de modelo é mudar o `.env`, sem tocar no código.

## Avaliação

O projeto tem um conjunto de **24 perguntas** (`avaliacao/perguntas.json`): 20 com resposta no documento e 4 que devem ser recusadas. O script `src/avaliar.py` mede duas coisas separadas:

- **Busca:** o texto que contém a resposta chegou entre os `k` trechos recuperados?
- **Resposta:** a resposta do LLM contém o que se espera? Nas recusas, ela diz que não encontrou?

```bash
python src/avaliar.py --so-busca --k 6     # só a busca, leva segundos
python src/avaliar.py --k 6                # busca + LLM
python src/diagnostico.py 7                # em que posição do ranking está a evidência da pergunta 7
```

Resultados sobre o Informe nº 80/2026 (26 trechos):

| Configuração | Busca | Resposta |
|---|---|---|
| Só busca, k=4 | 13/20 | n/a |
| Só busca, k=6 | 16/20 | n/a |
| Só busca, k=8 | 18/20 | n/a |
| Qwen3-4B-Instruct, k=6 | 16/20 | 17/24 |

- As 4 perguntas de recusa foram respondidas corretamente, sem respostas inventadas.
- Com um documento de só 26 trechos, `k=8` já cobre um terço dele. O resultado não vale para a base completa.
- Na rodada completa o critério de um item (escrita "art. 50, inc. IV") era rígido demais e foi corrigido; com isso a resposta vai a 18/24.

## Limitações conhecidas

- Listas curtas podem ser cortadas entre dois trechos, e a parte que sobra fica baixa no ranking.
- Tabelas do PDF viram texto corrido, o que enfraquece a busca por valores em tabela.
- O modelo de 4B às vezes recusa mesmo com a informação no contexto, principalmente com muitos trechos. Com menos trechos acerta mais.
- Cada pergunta é independente: o app não tem memória da conversa.
- Em CPU, cada resposta leva cerca de 1 minuto.

## Estrutura

```
rag-pdf-chat-anatel/
├── src/
│   ├── extrair.py        # leitura e limpeza do PDF
│   ├── chunking.py       # divisão em trechos com metadados
│   ├── banco.py          # conexão com o pgvector e embeddings
│   ├── indexar.py        # grava os trechos no banco
│   ├── buscar.py         # busca por similaridade
│   ├── llm.py            # escolhe o LLM pelo .env
│   ├── responder.py      # prompt + geração com citação
│   ├── app.py            # interface Streamlit
│   ├── avaliar.py        # avaliação da busca e da resposta
│   └── diagnostico.py    # posição da evidência no ranking
├── avaliacao/            # perguntas e resultados
├── docs/                 # diário de decisões e diagramas
├── docker-compose.yml
├── .env.example
└── requirements.txt
```

## Decisões de projeto

O passo a passo, com os problemas encontrados e o motivo de cada escolha, está em [`docs/diario.md`](docs/diario.md). Alguns destaques:

- **Limpeza antes de indexar:** o primeiro teste mostrou rodapés repetidos dominando a busca. Remover rodapés e assinaturas eletrônicas melhorou o resultado e tirou nomes de servidores do índice.
- **Reindexação idempotente:** os trechos têm ID derivado do conteúdo, e o indexador apaga as linhas do arquivo antes de regravar, para não deixar resíduo.
- **Avaliação antes de ajustar:** escolher `k` e tamanho dos trechos pelos números, não pela impressão de uma pergunta.
- **Reranker adiado:** ajudaria a busca, mas exige mais um modelo em memória. Fica como melhoria futura.

## Melhorias futuras (fora do escopo da v1.0)

- [ ] Indexar mais documentos e tratar a ambiguidade entre eles (filtro por arquivo ou processo)
- [ ] Chunking que preserve listas e tabelas
- [ ] Busca híbrida (vetor + palavras-chave) e reranker
- [ ] Memória de conversa na interface

## Dados e privacidade

Os PDFs não são versionados (`dados/` está no `.gitignore`), assim como o `.env`. Na extração, telefones são mascarados e blocos de assinatura eletrônica são removidos.

## Autor

**Wuldson Franco**
GitHub: [@wuldson-franco](https://github.com/wuldson-franco)
