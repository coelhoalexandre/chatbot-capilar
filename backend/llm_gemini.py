import json
import os
from google import genai
from pydantic import BaseModel

client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
MODELO_GEMINI = "gemini-3.5-flash-lite"


class ExtracaoSensor(BaseModel):
    intencao: str  # "relato_sintoma" | "feedback_positivo" | "feedback_negativo" | "saudacao"
    RESSECAMENTO: int | None = None
    POROSIDADE: int | None = None
    QUEBRA: int | None = None
    INELASTICIDADE: int | None = None
    FRIZZ: int | None = None
    ASPEREZA: int | None = None


def sensor_interpretar_mensagem(mensagem: str, historico: list[dict]) -> ExtracaoSensor:
    prompt = f"""
    Você é o módulo Sensor de um agente de recomendação capilar.
    Analise a mensagem do usuário e o histórico recente.
    Classifique a intenção em: 'relato_sintoma', 'feedback_positivo', 'feedback_negativo' ou 'saudacao'.
    Extraia APENAS as características capilares mencionadas (ou claramente inferidas) na escala inteira de 0 a 5:
    - 0 = normal / sem queixa
    - 1 a 2 = leve
    - 3 = moderado
    - 4 a 5 = intenso / grave
    Deixe como null o que NÃO foi mencionado.

    Histórico recente: {json.dumps(historico, ensure_ascii=False)}
    Mensagem atual: "{mensagem}"
    """
    resp = client.models.generate_content(
        model=MODELO_GEMINI,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": ExtracaoSensor,
        },
    )
    return ExtracaoSensor.model_validate_json(resp.text)


def _descrever_intensidade_natural(nota: float) -> str:
    if nota <= 1.0:
        return "manutenção leve no dia a dia"
    if nota < 3.0:
        return "cuidado moderado na rotina"
    return "cuidado intensivo na rotina"


def atuador_gerar_resposta(contexto_decisao: dict, historico: list[dict]) -> str:
    # Prepara um resumo sem números técnicos, escalas ou nomes de algoritmos
    sintomas_identificados = [
        k.lower()
        for k, v in contexto_decisao.get("checklist_atual", {}).items()
        if v is not None and v > 0
    ]

    atualizacao_q = contexto_decisao.get("atualizacao_q")
    situacao_feedback = None
    if atualizacao_q:
        if atualizacao_q.get("recompensa", 0) < 0:
            situacao_feedback = "o usuário relatou que o produto anterior não funcionou bem"
        else:
            situacao_feedback = "o usuário gostou do produto recomendado"

    resumo_humano: dict = {
        "modo": contexto_decisao.get("modo"),
        "queixas_do_cliente": sintomas_identificados,
        "situacao_feedback": situacao_feedback,
    }

    if contexto_decisao.get("modo") == "triagem":
        resumo_humano["perguntar_naturalmente_sobre"] = [
            s.lower() for s in contexto_decisao.get("perguntar_sobre", [])
        ]
    else:
        rec = contexto_decisao.get("produto_escolhido_qlearning") or {}
        produto = rec.get("produto") or {}
        etapa = (contexto_decisao.get("etapa_prioritaria") or "").lower().replace("_", " ")
        nota = float(contexto_decisao.get("intensidade_rotina_0_a_5", 0.0))

        resumo_humano["foco_do_tratamento"] = etapa
        resumo_humano["nivel_de_cuidado"] = _descrever_intensidade_natural(nota)
        resumo_humano["produto_indicado"] = produto.get("nome")
        resumo_humano["principio_ativo"] = produto.get("ativo")

    prompt = f"""
    Você é uma especialista humana em cuidados capilares conversando diretamente com uma cliente em um chat.

    REGRAS OBRIGATÓRIAS DE TOM E ESTILO:
    1. Fale de forma acolhedora, natural, fluida e objetiva, como uma consultora de salão ou tricologista conversando no WhatsApp.
    2. PROIBIDO mencionar termos técnicos ou computacionais: nunca use palavras como "sistema", "algoritmo", "modelo", "cálculo", "escala", "nota", "intensidade calculada", "recalculou", "estratégia", "cluster", "dados" ou "tabela".
    3. PROIBIDO citar números de pontuação ou escalas (nunca escreva coisas como "3.93" ou "de 0 a 5").
    4. Não use formatação Markdown, negrito ou asteriscos (*). Escreva apenas texto limpo.
    5. Recomende SOMENTE o produto informado em 'produto_indicado' e explique de forma simples como o 'principio_ativo' ajuda nas queixas do cliente.
    6. Se 'situacao_feedback' indicar que o produto anterior não funcionou, demonstre empatia e apresente a nova opção como uma alternativa mais adequada para testar agora, sem dizer que "registrou falha".
    7. Se o modo for 'triagem', faça 1 ou 2 perguntas curtas e naturais sobre os pontos em 'perguntar_naturalmente_sobre' para entender melhor o fio antes de indicar um produto.

    Histórico recente da conversa: {json.dumps(historico, ensure_ascii=False)}
    Contexto da consulta: {json.dumps(resumo_humano, ensure_ascii=False)}
    """
    resp = client.models.generate_content(
        model=MODELO_GEMINI,
        contents=prompt,
    )
    return resp.text.strip()