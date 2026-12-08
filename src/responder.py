import sys
import re

from buscar import buscar
from llm import obter_llm

INSTRUCOES = """Você responde perguntas sobre documentos da Anatel usando SOMENTE os trechos fornecidos.

Regras:
1. Use apenas informações presentes nos trechos. Não use conhecimento externo.
2. Cite a fonte de cada informação no formato [arquivo, p. N].
3. Se os trechos não contêm a resposta, diga exatamente: "Não encontrei isso nos trechos recuperados."
4. Se a pergunta pede um total e o total não está escrito, liste cada valor encontrado com sua fonte e some apenas se todos os valores necessários estiverem nos trechos. Mostre a conta.
5. Responda em português, de forma direta."""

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
        blocos.append(f"[{m['arquivo']}, p. {m['pagina']}]\n{doc.page_content}")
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