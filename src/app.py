import os

import streamlit as st

from responder import responder

st.set_page_config(page_title="RAG Anatel", page_icon="📄", layout="centered")

st.title("Pergunte aos PADOs da Anatel")
st.caption("As respostas usam só trechos dos documentos indexados e citam arquivo e página.")

with st.sidebar:
    st.header("Configuração")
    k = st.slider("Trechos enviados ao modelo (k)", min_value=1, max_value=10, value=6)
    st.write(f"Provedor: **{os.getenv('LLM_PROVEDOR', 'claude')}**")
    st.write(f"Modelo: **{os.getenv('LLM_MODELO') or '(padrão)'}**")
    st.caption("Provedor e modelo vêm do arquivo .env.")
    if st.button("Limpar conversa"):
        st.session_state.mensagens = []
        st.rerun()

if "mensagens" not in st.session_state:
    st.session_state.mensagens = []


def seguro(texto):
    # O Streamlit trata $...$ como fórmula matemática; "R$" precisa de escape.
    return texto.replace("$", "\\$")


def resumir(resultados):
    return [
        {
            "arquivo": doc.metadata["arquivo"],
            "pagina": doc.metadata["pagina"],
            "distancia": distancia,
            "texto": doc.page_content,
        }
        for doc, distancia in resultados
    ]


def mostrar_trechos(trechos):
    with st.expander(f"Trechos usados ({len(trechos)})"):
        for t in trechos:
            st.markdown(f"**{t['arquivo']} · p. {t['pagina']}** · distância {t['distancia']:.3f}")
            st.text(t["texto"])


for msg in st.session_state.mensagens:
    with st.chat_message(msg["papel"]):
        st.markdown(seguro(msg["texto"]))
        if msg.get("trechos"):
            mostrar_trechos(msg["trechos"])

pergunta = st.chat_input("Faça uma pergunta sobre os documentos")

if pergunta:
    st.session_state.mensagens.append({"papel": "user", "texto": pergunta})
    with st.chat_message("user"):
        st.markdown(seguro(pergunta))

    with st.chat_message("assistant"):
        try:
            with st.spinner("Buscando nos documentos e gerando a resposta..."):
                texto, resultados = responder(pergunta, k=k)
        except Exception as e:
            st.error(f"Não consegui responder: {e}")
            st.caption("Confira se o Docker (banco) e o Ollama estão rodando.")
        else:
            st.markdown(seguro(texto))
            trechos = resumir(resultados)
            mostrar_trechos(trechos)
            st.session_state.mensagens.append(
                {"papel": "assistant", "texto": texto, "trechos": trechos}
            )