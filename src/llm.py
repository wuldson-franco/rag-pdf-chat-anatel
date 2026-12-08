import os

from dotenv import load_dotenv

load_dotenv()

def obter_llm():
    provedor = os.getenv("LLM_PROVEDOR", "claude").lower()
    modelo = os.getenv("LLM_MODELO")

    if provedor == "claude":
        from langchain_anthropic import ChatAnthropic

        return ChatAnthropic(
            model=modelo or "claude-haiku-5-5",
            temperature=0,
            max_tokens=1024,
        )

    if provedor == "ollama":
        from langchain_ollama import ChatOllama

        return ChatOllama(
            model=modelo or "qwen3:4b",
            temperature=0,
            base_url=os.getenv("OLLAMA_URL", "http://localhost:11434"),
            reasoning=False # Esse parâmetro diz ao Ollama para não usar o modo de raciocínio.
        )

    raise ValueError(f"LLM_PROVEDOR desconhecido: {provedor}")