import json
import re
from pathlib import Path
import unicodedata

STOPWORDS = {
    "o", "a", "os", "as", "de", "do", "da", "dos", "das", "e", "é", "que",
    "para", "pra", "com", "sem", "um", "uma", "no", "na", "em", "por",
    "meu", "minha", "meu", "cabelo", "fio", "como", "porque", "porquê",
    "que", "qual", "quais", "é", "são", "ser", "está", "estão",
}

def _normalizar(texto: str) -> list[str]:
    texto = texto.lower()
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^\w\s]", " ", texto)
    return [p for p in texto.split() if p and p not in STOPWORDS]

def carregar_conhecimento(caminho: Path) -> list[dict]:
    if not caminho.is_file():
        return []
    return json.loads(caminho.read_text(encoding="utf-8"))


def buscar_conhecimento(pergunta, base, limite=2):
    tokens = set(_normalizar(pergunta))
    if not tokens or not base:
        return []
    pontuados = []
    for entrada in base:
        termos = set(_normalizar(" ".join(entrada.get("termos", []))))
        termos |= set(_normalizar(entrada.get("titulo", "")))

        acertos = 0
        for t in tokens:
            for termo in termos:
                if t == termo or (len(t) >= 4 and termo.startswith(t)) or (len(termo) >= 4 and t.startswith(termo)):
                    acertos += 1
                    break
        if acertos:
            pontuados.append((acertos, entrada))
    pontuados.sort(key=lambda x: x[0], reverse=True)
    return [e for _, e in pontuados[:limite]]
