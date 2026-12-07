import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from filelock import FileLock
from pydantic import BaseModel

from agente import AgenteCapilarEstado
from apriori_tid import AprioriTidPuro
from dados import CARACTERISTICAS, carregar_base_unificada
from conhecimento import buscar_conhecimento, carregar_conhecimento
from kmeans import KMeansPuro
from llm_gemini import (
    ExtracaoSensor,
    atuador_gerar_resposta,
    sensor_interpretar_mensagem,
    validar_modelo,
)
from q_learning import QLearningPuro

app = FastAPI(title="Chatbot Capilar IA - Python Puro")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DIR_DADOS = Path(__file__).parent / "data"
CAMINHO_SESSOES = DIR_DADOS / "sessoes.json"
CAMINHO_LOCK = DIR_DADOS / "sessoes.lock"
CONHECIMENTO = carregar_conhecimento(DIR_DADOS / "conhecimento.json")

base_treino = carregar_base_unificada(DIR_DADOS)
validar_modelo()

kmeans = KMeansPuro(k=6, semente=42)
kmeans.treinar(base_treino)
print(f"[kmeans] tamanhos dos clusters: {kmeans.tamanhos_clusters}")

apriori = AprioriTidPuro(suporte_min=0.85, confianca_min=0.70, max_tam=3)
apriori.treinar(base_treino)

qlearning = QLearningPuro(DIR_DADOS / "catalogo_produtos.json", DIR_DADOS / "q_table.json")


REGRAS_DOMINIO = [
    (lambda c: (c.get("INELASTICIDADE") or 0) >= 1, "QUEBRA", ">=1"),
    (lambda c: (c.get("INELASTICIDADE") or 0) >= 3, "QUEBRA", ">=3"),
    (lambda c: (c.get("RESSECAMENTO") or 0) >= 3, "POROSIDADE", ">=2"),
    (
        lambda c: (c.get("QUEBRA") or 0) >= 1 or (c.get("POROSIDADE") or 0) >= 1,
        "FRIZZ",
        ">=1",
    ),
]

REGRAS_INCREMENTAIS = [
    ("INELASTICIDADE", "QUEBRA", 1),
    ("QUEBRA", "FRIZZ", 1),
    ("POROSIDADE", "FRIZZ", 1),
]

LIMIAR_SECUNDARIA = 1.75
MAX_ETAPAS = 3


def _somar_com_teto(valor_base: int, incremento: int, teto: int = 5) -> int:
    return min(teto, valor_base + incremento)


def aplicar_regras_dominio(checklist: dict) -> dict:
    novo = dict(checklist)
    for cond, col, nivel in REGRAS_DOMINIO:
        if novo.get(col) is not None:
            continue
        if not cond(novo):
            continue
        if nivel.startswith(">=") or nivel.startswith("<="):
            novo[col] = int(nivel[2:])
    return novo


def aplicar_regras_incrementais(checklist: dict) -> dict:
    novo = dict(checklist)
    for origem, alvo, base in REGRAS_INCREMENTAIS:
        valor_origem = novo.get(origem)
        if valor_origem is None:
            continue
        incremento = max(0, valor_origem - 1)
        if incremento == 0:
            continue
        valor_inferido = _somar_com_teto(base, incremento)
        atual = novo.get(alvo)
        if atual is None or valor_inferido > atual:
            novo[alvo] = valor_inferido
    return novo


def definir_etapas_para_recomendar(
    intensidade_rotina: dict[str, float],
    limiar_secundaria: float = LIMIAR_SECUNDARIA,
    max_etapas: int = MAX_ETAPAS,
) -> list[tuple[str, float]]:
    etapas = [
        (etapa, nota)
        for etapa, nota in intensidade_rotina.items()
        if etapa != "MANTER_ROTINA"
    ]
    etapas.sort(key=lambda x: x[1], reverse=True)
    if not etapas or etapas[0][1] <= 1.75:
        nota = etapas[0][1] if etapas else 0.0
        return [("MANTER_ROTINA", nota)]

    selecionadas = [etapas[0]]
    for etapa, nota in etapas[1:]:
        if len(selecionadas) >= max_etapas:
            break
        if nota >= limiar_secundaria:
            selecionadas.append((etapa, nota))
    return selecionadas


def carregar_sessao(session_id: str) -> AgenteCapilarEstado:
    with FileLock(str(CAMINHO_LOCK)):
        if CAMINHO_SESSOES.is_file():
            todas = json.loads(CAMINHO_SESSOES.read_text(encoding="utf-8"))
            if session_id in todas:
                return AgenteCapilarEstado.from_dict(todas[session_id])
    return AgenteCapilarEstado()


def salvar_sessao(session_id: str, agente: AgenteCapilarEstado) -> None:
    with FileLock(str(CAMINHO_LOCK)):
        todas = {}
        if CAMINHO_SESSOES.is_file():
            todas = json.loads(CAMINHO_SESSOES.read_text(encoding="utf-8"))
        todas[session_id] = agente.to_dict()
        CAMINHO_SESSOES.write_text(
            json.dumps(todas, indent=2, ensure_ascii=False), encoding="utf-8"
        )


class ChatRequest(BaseModel):
    session_id: str
    mensagem: str


MENSAGEM_DESPEDIDA = (
    "Fico feliz que seu cabelo esteja bem! Sua rotina de manutenção já está "
    "indicada. Se um dia surgir alguma queixa, é só voltar que eu te ajudo. Até mais!"
)

GATILHOS_PERGUNTA = (
    "o que é", "o que e", "para que serve", "devo ", "como funciona",
    "é verdade", "e verdade", "literalmente", "me explica", "explica",
    "qual a diferença", "qual o melhor", "vale a pena", "pode",
)


def _texto_para_busca(agente: AgenteCapilarEstado, mensagem_atual: str) -> str:
    ultima_user = ""
    for msg in reversed(list(agente.historico)):
        if msg.get("role") == "user":
            ultima_user = msg.get("content", "")
            break
    return f"{ultima_user} {mensagem_atual}".strip()


def _eh_pergunta_conceitual(mensagem: str) -> bool:
    texto = mensagem.lower().strip()
    if "?" in mensagem:
        return True
    return any(g in texto for g in GATILHOS_PERGUNTA)


@app.post("/api/chat")
def conversar(req: ChatRequest):
    agente = carregar_sessao(req.session_id)

    if agente.consulta_encerrada:
        try:
            percepcao_reabertura = sensor_interpretar_mensagem(
                req.mensagem, list(agente.historico)
            )
        except Exception:
            percepcao_reabertura = ExtracaoSensor(intencao="saudacao")

        if percepcao_reabertura.intencao == "relato_sintoma":
            agente.consulta_encerrada = False
            agente.estado = {col: None for col in CARACTERISTICAS}
            agente.origem = {col: None for col in CARACTERISTICAS}
            agente.recomendacoes_ativas = []
            percepcao = percepcao_reabertura
        else:
            trechos_despedida = buscar_conhecimento(
                _texto_para_busca(agente, req.mensagem), CONHECIMENTO
            )
            agente.registrar_mensagem("user", req.mensagem)

            if trechos_despedida and _eh_pergunta_conceitual(req.mensagem):
                contexto_despedida = {
                    "modo": "duvida",
                    "checklist_atual": agente.estado,
                    "conhecimento_relevante": trechos_despedida,
                }
                try:
                    resposta_texto = atuador_gerar_resposta(
                        contexto_despedida, list(agente.historico)
                    )
                except Exception:
                    resposta_texto = MENSAGEM_DESPEDIDA
            else:
                resposta_texto = MENSAGEM_DESPEDIDA

            agente.registrar_mensagem("assistant", resposta_texto)
            salvar_sessao(req.session_id, agente)

            return {
                "resposta": resposta_texto,
                "debug_ia": {
                    "checklist": agente.estado,
                    "origem": agente.origem,
                    "historico_6_mensagens": list(agente.historico),
                    "kmeans": {
                        "cluster_vencedor": None,
                        "distancias": [],
                        "intensidade_rotina": {},
                        "centroide": {},
                        "ignorado": True,
                    },
                    "regras_apriori": [],
                    "deduzidos": {},
                    "recomendacoes": [],
                    "q_table": qlearning.q_table,
                    "atualizacoes_q": [],
                    "conhecimento_relevante": trechos_despedida,
                    "consulta_encerrada": True,
                    "reaberta": False,
                },
            }
    else:
        percepcao = None

    agente.registrar_mensagem("user", req.mensagem)

    if percepcao is None:
        try:
            percepcao = sensor_interpretar_mensagem(req.mensagem, list(agente.historico))
        except Exception:
            percepcao = ExtracaoSensor(intencao="saudacao")

    if percepcao.intencao == "relato_sintoma":
        brutos_llm = {
            col: getattr(percepcao, col)
            for col in CARACTERISTICAS
            if getattr(percepcao, col) is not None
        }
    else:
        brutos_llm = {}

    com_regras = aplicar_regras_dominio(brutos_llm)
    com_regras = aplicar_regras_incrementais(com_regras)
    so_regras = {
        col: val
        for col, val in com_regras.items()
        if brutos_llm.get(col) != val
    }

    agente.atualizar_estado(brutos_llm, origem="observado")
    agente.atualizar_estado(so_regras, origem="regra_incremental")

    atualizacoes_q: list[dict] = []
    if (
        percepcao.intencao in ("feedback_positivo", "feedback_negativo")
        and agente.recomendacoes_ativas
    ):
        recompensa = 1.0 if percepcao.intencao == "feedback_positivo" else -1.0
        for rec in agente.recomendacoes_ativas:
            atualizacoes_q.append(
                qlearning.atualizar_q(rec["etapa"], rec["produto"]["id"], recompensa)
            )
        agente.recomendacoes_ativas = []

    regras_apriori = apriori.consultar(agente.estado)

    if percepcao.intencao == "relato_sintoma":
        inferidos_apriori = apriori.inferir(agente.estado)
        deduzidos: dict[str, int] = {}
        for col, info in inferidos_apriori.items():
            valor_minimo = info["valor_minimo"]
            atual = agente.estado.get(col)
            if atual is None or valor_minimo > atual:
                deduzidos[col] = valor_minimo
        if deduzidos:
            agente.atualizar_estado(deduzidos, origem="apriori")
    else:
        inferidos_apriori = {}
        deduzidos = {}

    trechos_conhecimento = buscar_conhecimento(
        _texto_para_busca(agente, req.mensagem), CONHECIMENTO
    )

    kmeans_ignorado = {
        "cluster_vencedor": None,
        "distancias": [],
        "intensidade_rotina": {},
        "centroide": {},
        "ignorado": True,
    }

    if (
        _eh_pergunta_conceitual(req.mensagem)
        and trechos_conhecimento
        and not agente.sem_queixas()
        and percepcao.intencao not in ("feedback_positivo", "feedback_negativo")
    ):
        contexto = {
            "modo": "duvida",
            "checklist_atual": agente.estado,
            "conhecimento_relevante": trechos_conhecimento,
        }
        recomendacoes = []
        resultado_kmeans = kmeans_ignorado
    elif percepcao.intencao == "sem_queixas" or agente.sem_queixas():
        rec = qlearning.escolher_produto("MANTER_ROTINA")
        agente.recomendacoes_ativas = [rec]
        agente.consulta_encerrada = True
        contexto = {
            "modo": "manutencao",
            "checklist_atual": agente.estado,
            "produto_escolhido_qlearning": rec,
        }
        recomendacoes = [rec]
        resultado_kmeans = kmeans_ignorado
    elif atualizacoes_q:
        contexto = {
            "modo": "feedback",
            "checklist_atual": agente.estado,
            "atualizacoes_q": atualizacoes_q,
        }
        recomendacoes = []
        resultado_kmeans = kmeans_ignorado
    elif not agente.pronto_para_recomendar():
        contexto = {
            "modo": "triagem",
            "checklist_atual": agente.estado,
            "perguntar_sobre": agente.sintomas_a_perguntar(regras_apriori),
            "regras_apriori_sugeridas": regras_apriori,
        }
        recomendacoes = []
        resultado_kmeans = kmeans_ignorado
    else:
        resultado_kmeans = kmeans.classificar(agente.estado)
        etapas = definir_etapas_para_recomendar(resultado_kmeans["intensidade_rotina"])
        if etapas[0][0] == "MANTER_ROTINA":
            recomendacoes = [qlearning.escolher_produto("MANTER_ROTINA")]
        else:
            recomendacoes = [qlearning.escolher_produto(etapa) for etapa, _ in etapas]
        agente.recomendacoes_ativas = recomendacoes
        contexto = {
            "modo": "recomendacao",
            "checklist_atual": agente.estado,
            "kmeans": resultado_kmeans,
            "etapas_prioritarias": [
                {"etapa": e, "nota": n} for e, n in etapas
            ],
            "produtos_recomendados": [
                {
                    "etapa": r["etapa"],
                    "produto": r["produto"],
                    "q_valor": r["q_valor"],
                    "modo": r["modo"],
                }
                for r in recomendacoes
            ],
            "regras_apriori": regras_apriori,
            "atualizacoes_q": atualizacoes_q,
        }

    contexto["conhecimento_relevante"] = trechos_conhecimento

    try:
        resposta_texto = atuador_gerar_resposta(contexto, list(agente.historico))
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[atuador] ERRO: {e!r}")
        resposta_texto = (
            "Tive um problema momentâneo para montar sua recomendação. "
            "Pode reformular sua última mensagem?"
        )

    agente.registrar_mensagem("assistant", resposta_texto)
    salvar_sessao(req.session_id, agente)

    return {
        "resposta": resposta_texto,
        "debug_ia": {
            "checklist": agente.estado,
            "origem": agente.origem,
            "historico_5_mensagens": list(agente.historico),
            "kmeans": resultado_kmeans,
            "regras_apriori": regras_apriori,
            "deduzidos": deduzidos,
            "inferidos_apriori": inferidos_apriori,
            "recomendacoes": recomendacoes,
            "q_table": qlearning.q_table,
            "atualizacoes_q": atualizacoes_q,
            "conhecimento_relevante": trechos_conhecimento,
            "consulta_encerrada": agente.consulta_encerrada,
        },
    }
