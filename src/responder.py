import sys
import re

from buscar import buscar
from llm import obter_llm

INSTRUCOES = """Você responde perguntas sobre documentos da Anatel usando SOMENTE os trechos fornecidos.

Cada trecho começa com um cabeçalho [arquivo, p. N, processo X]. O número do processo faz parte das informações do documento e pode ser usado nas respostas.

Regras:
1. Use apenas informações presentes nos trechos. Não use conhecimento externo.
2. Leia todos os trechos antes de responder. Só diga que não encontrou se NENHUM trecho tiver a informação.
3. Em perguntas que pedem uma lista, percorra todos os trechos e inclua todos os itens encontrados.
4. Cite a fonte de cada informação no formato [arquivo, p. N], sem o número do processo.
5. Se os trechos não contêm a resposta, responda apenas: "Não encontrei isso nos trechos recuperados."
6. Se a pergunta pede um total e o total não está escrito, liste cada valor encontrado com sua fonte e some apenas se todos os valores necessários estiverem nos trechos. Mostre a conta.
7. Responda em português, de forma direta."""

# limpa o texto extra do raciocinio do Olama
def limpar_raciocinio(texto):
    texto = re.sub(r"<think>.*?</think>", "", texto, flags=re.S)
    if "</think>" in texto:
        texto = texto.split("</think>")[-1]
    return texto.strip()

def montar_contexto(resultados):
    blocos = []
    for doc, _ in resultados:
        m = doc.metadata
        cabecalho = f"[{m['arquivo']}, p. {m['pagina']}, processo {m['processo']}]"
        blocos.append(f"{cabecalho}\n{doc.page_content}")
    return "\n\n".join(blocos)

def texto_da_resposta(resposta):
    conteudo = resposta.content
    if not isinstance(conteudo, str):
        conteudo = "".join(b.get("text", "") for b in conteudo if isinstance(b, dict))
    return limpar_raciocinio(conteudo)

def responder(pergunta, k=6):
    resultados = buscar(pergunta, k=k)
    contexto = montar_contexto(resultados)
    mensagens = [
        ("system", INSTRUCOES),
        ("human", f"Trechos:\n{contexto}\n\nPergunta: {pergunta} /no_think"),
    ]
    resposta = obter_llm().invoke(mensagens)
    return texto_da_resposta(resposta), resultados


if __name__ == "__main__":
    pergunta = " ".join(sys.argv[1:])
    texto, resultados = responder(pergunta)
    print(texto)
    print("\n--- trechos usados ---")
    for doc, dist in resultados:
        m = doc.metadata
        print(f"[{dist:.3f}] {m['arquivo']} | p. {m['pagina']}")