import json
import os
from google import genai
from pydantic import BaseModel

_api_key = os.environ.get("GEMINI_API_KEY")
if not _api_key:
    raise RuntimeError("Defina a variável de ambiente GEMINI_API_KEY antes de subir o app.")
client = genai.Client(api_key=_api_key)
MODELO_GEMINI = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")


class ExtracaoSensor(BaseModel):
    intencao: str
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

    Classifique a intenção em UMA das opções:
    - 'sem_queixas': o usuário afirma explicitamente que NÃO tem queixas
      (ex: "não tenho queixas", "meu cabelo está bem", "está tudo normal",
      "nenhum problema", "está ótimo"). Nesse caso, deixe TODAS as
      características como null. NÃO preencha com 0.
    - 'relato_sintoma': o usuário descreve uma queixa capilar.
    - 'feedback_positivo': elogia o produto/resultado anterior.
    - 'feedback_negativo': reclama do produto/resultado anterior.
    - 'saudacao': cumprimento sem conteúdo sobre o cabelo.

    Quando a intenção for 'relato_sintoma', extraia APENAS as características
    capilares explicitamente mencionadas pelo usuário na escala inteira de 0 a 5. Se for mencionado
    algo relacionado a dano solar ou químico, use de 'conhecimento' para inferir queixas:
    - 0 = normal / sem queixa PARA AQUELA característica
    - 1 a 2 = leve
    - 3 = moderado
    - 4 a 5 = intenso / grave
    Deixe como null o que NÃO foi mencionado.
    Quando o usuário queixar-se de queda, fios brancos, coceira ou caspa, fale o que sabe de 'conhecimento' e volte a consultoria normal.
    NÃO infira uma característica a partir de outra. Se o usuário falou de
    inelasticidade mas não de frizz, deixe FRIZZ como null.
    IMPORTANTE: só use 0 quando o usuário tiver mencionado aquela característica
    especificamente e dito que está normal. Se o usuário disser que não tem
    queixas em geral, use 'sem_queixas' e tudo null.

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


def validar_modelo() -> None:
    try:
        client.models.generate_content(model=MODELO_GEMINI, contents="ping")
        print(f"[llm] Modelo {MODELO_GEMINI} OK.")
    except Exception as e:
        print(f"[llm] AVISO: Gemini indisponível no boot ({e}). "
              f"O chat vai usar fallback até a rede voltar.")


def _descrever_intensidade_natural(nota: float) -> str:
    if nota <= 1.0:
        return "manutenção leve no dia a dia"
    if nota <= 3.0:
        return "cuidado moderado na rotina"
    return "cuidado intensivo na rotina"


def atuador_gerar_resposta(contexto_decisao: dict, historico: list[dict]) -> str:
    modo = contexto_decisao.get("modo")

    if modo == "manutencao":
        rec = contexto_decisao.get("produto_escolhido_qlearning") or {}
        produto = rec.get("produto") or {}
        conhecimento = contexto_decisao.get("conhecimento_relevante") or []
        resumo_humano = {
            "modo": "manutencao",
            "situacao": "o usuário afirmou não ter queixas capilares",
            "produto_de_manutencao": produto.get("nome"),
            "principio_ativo": produto.get("ativo"),
            "conhecimento": [
                {"titulo": c["titulo"], "conteudo": c["conteudo"]} for c in conhecimento
            ],
        }

        prompt = f"""
        Você é VitórIA, uma especialista humana em cuidados capilares conversando
        diretamente com uma cliente em um chat.

        A cliente disse que NÃO tem queixas — o cabelo está bem.
        Reconheça isso com um elogio curto e natural, e ofereça o produto
        de manutenção como forma de PRESERVAR o que já está bom. Não trate
        como se houvesse problema. Não use tom de "diagnóstico".

        REGRAS OBRIGATÓRIAS DE TOM E ESTILO:
        1. Fale de forma acolhedora, natural, fluida e objetiva, como uma
           consultora de salão conversando no WhatsApp.
        2. PROIBIDO mencionar termos técnicos ou computacionais: nunca use
           "sistema", "algoritmo", "modelo", "cálculo", "escala", "nota",
           "cluster", "dados", "tabela".
        3. PROIBIDO citar números de pontuação ou escalas.
        4. Não use Markdown, negrito ou asteriscos. Texto limpo.
        5. Recomende SOMENTE o produto informado em 'produto_de_manutencao'
           e explique de forma simples como o 'principio_ativo' ajuda a
           MANTER o cabelo saudável (não a corrigir um problema).
        6. Máximo 3 frases.
        7. Se 'conhecimento' tiver conteúdo e a cliente perguntar um
           conceito, use esses trechos como fonte. Não invente além do que está ali.

        Histórico recente: {json.dumps(historico, ensure_ascii=False)}
        Contexto: {json.dumps(resumo_humano, ensure_ascii=False)}
        """
        resp = client.models.generate_content(model=MODELO_GEMINI, contents=prompt)
        return resp.text.strip()

    if modo == "duvida":
        conhecimento = contexto_decisao.get("conhecimento_relevante") or []
        resumo_humano = {
            "modo": "duvida",
            "conhecimento": [
                {"titulo": c["titulo"], "conteudo": c["conteudo"]} for c in conhecimento
            ],
        }
        prompt = f"""
        Você é VitórIA, uma especialista humana em cuidados capilares conversando
        com uma cliente no WhatsApp. Ela fez uma PERGUNTA CONCEITUAL.

        REGRA MAIS IMPORTANTE: responda usando PRIMARIAMENTE o
        'conhecimento'. Se o conhecimento contradiz o
        senso comum, SIGA O CONHECIMENTO. Ele é a fonte oficial.
        Não invente informações além dele. Se o conhecimento não cobrir a
        pergunta, diga que não tem certeza.

        Outras regras:
        1. Tom acolhedor, natural, direto, como consultora no WhatsApp.
        2. NÃO recomende produtos nesta resposta.
        3. NÃO faça perguntas de triagem — a cliente quer uma explicação.
        4. Sem Markdown, sem números de escala, sem termos técnicos de IA.
        5. Máximo 5 frases.
        6. Não deduza o gênero do cliente.

        Histórico recente: {json.dumps(historico, ensure_ascii=False)}
        Contexto: {json.dumps(resumo_humano, ensure_ascii=False)}
        """
        resp = client.models.generate_content(model=MODELO_GEMINI, contents=prompt)
        return resp.text.strip()

    sintomas_identificados = [
        k.lower()
        for k, v in contexto_decisao.get("checklist_atual", {}).items()
        if v is not None and v > 0
    ]

    atualizacoes_q = contexto_decisao.get("atualizacoes_q") or []
    situacao_feedback = None
    if atualizacoes_q:
        recompensa = atualizacoes_q[0].get("recompensa", 0)
        if recompensa < 0:
            situacao_feedback = "o usuário relatou que o produto anterior não funcionou bem"
        else:
            situacao_feedback = "o usuário gostou do produto recomendado"

    conhecimento = contexto_decisao.get("conhecimento_relevante") or []

    resumo_humano: dict = {
        "modo": modo,
        "queixas_do_cliente": sintomas_identificados,
        "situacao_feedback": situacao_feedback,
    }

    if modo == "triagem":
        resumo_humano["perguntar_naturalmente_sobre"] = [
            s.lower() for s in contexto_decisao.get("perguntar_sobre", [])
        ]
    else:
        produtos = contexto_decisao.get("produtos_recomendados") or []
        etapas = contexto_decisao.get("etapas_prioritarias") or []

        resumo_humano["rotina_recomendada"] = [
            {
                "etapa": p["etapa"].lower().replace("_", " "),
                "produto": (p.get("produto") or {}).get("nome"),
                "principio_ativo": (p.get("produto") or {}).get("ativo"),
            }
            for p in produtos
        ]
        if etapas:
            primeira = etapas[0]
            nota = primeira.get("nota") if isinstance(primeira, dict) else primeira[1]
            if nota is not None:
                resumo_humano["nivel_de_cuidado"] = _descrever_intensidade_natural(float(nota))

    resumo_humano["conhecimento"] = [
        {"titulo": c["titulo"], "conteudo": c["conteudo"]} for c in conhecimento
    ]

    prompt = f"""
    Você é VitórIA, uma especialista humana em cuidados capilares conversando diretamente
    com uma cliente em um chat.

    REGRAS OBRIGATÓRIAS DE TOM E ESTILO:
    1. Fale de forma acolhedora, natural, fluida e objetiva, como uma consultora
       de salão ou tricologista conversando no WhatsApp.
    2. PROIBIDO mencionar termos técnicos ou computacionais: nunca use palavras
       como "sistema", "algoritmo", "modelo", "cálculo", "escala", "nota",
       "intensidade calculada", "recalculou", "estratégia", "cluster", "dados"
       ou "tabela".
    3. PROIBIDO citar números de pontuação ou escalas.
    4. Não use formatação Markdown, negrito ou asteriscos. Escreva apenas texto limpo.
    5. Recomende os produtos em 'rotina_recomendada', explicando o papel de cada
       um na rotina (ex.: um para nutrir, outro para reparar). Se houver mais de
       um, deixe claro que são complementares e qual usar primeiro. Não invente
       produtos além dos listados. Se houver apenas um, foque nele.
    6. Se 'situacao_feedback' indicar que o produto anterior não funcionou,
       demonstre empatia e apresente a nova rotina como uma alternativa mais
       adequada para testar agora, sem dizer que "registrou falha".
    7. Se o modo for 'triagem', faça 1 ou 2 perguntas curtas e naturais sobre os
       pontos em 'perguntar_naturalmente_sobre'.
    8. Se 'conhecimento' tiver conteúdo, use esses trechos como fonte
       para explicar conceitos que o usuário perguntar (porosidade, frizz,
       acidificação, etc.). Não invente informações além do que está ali.
       Se o usuário perguntar um conceito que não está em 'conhecimento',
       responda de forma geral e curta, sem inventar detalhes técnicos específicos.
    9. A ORDEM de uso dos produtos na rotina é SEMPRE esta, independentemente
       da ordem em que apareçam em 'rotina_recomendada':
       pré-shampoo (preferivelmente para cabelos ressecados ou antes da utilização de shampoos detox),
       shampoo, acidificante, máscara de reparação/nutrição, condicionador (caso a máscara não seja
       condicionante; se a máscara já condicionar, não precisa), protetor
       térmico (caso use secador), finalizadores (cremes, gelatinas, mousses), e formador de filme após a secagem.
       Ao montar a resposta, respeite essa sequência. Se algum produto da
       rotina não se encaixar em nenhuma dessas etapas, mencione-o ao final.
       Não invente produtos que não estejam em 'rotina_recomendada'.

    Histórico recente da conversa: {json.dumps(historico, ensure_ascii=False)}
    Contexto da consulta: {json.dumps(resumo_humano, ensure_ascii=False)}
    """
    resp = client.models.generate_content(model=MODELO_GEMINI, contents=prompt)
    return resp.text.strip()
