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


def atuador_gerar_resposta(contexto_decisao: dict, historico: list[dict]) -> str:
    prompt = f"""
    Você é o módulo Atuador de um consultor capilar inteligente.
    Explique de forma clara, empática e objetiva a decisão calculada pelos algoritmos (sem inventar produtos fora do JSON).
    Lembre-se da escala de rotina: 0 significa manter a rotina atual; 5 significa aumentar drasticamente aquela etapa na rotina.
    Se o modo for 'triagem', faça 1 ou 2 perguntas curtas sobre os sintomas faltantes.
    Não utilizes asteriscos (**), negrito ou qualquer formatação Markdown na resposta; escreve apenas texto simples.

    Histórico (últimas 5 mensagens): {json.dumps(historico, ensure_ascii=False)}
    Dados dos algoritmos: {json.dumps(contexto_decisao, ensure_ascii=False)}
    """
    resp = client.models.generate_content(
        model=MODELO_GEMINI,
        contents=prompt,
    )
    return resp.text