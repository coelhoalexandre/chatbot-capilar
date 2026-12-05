import json
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agente import AgenteCapilarEstado
from apriori_tid import AprioriTidPuro
from dados import CARACTERISTICAS, carregar_base_unificada
from kmeans import KMeansPuro
from llm_gemini import atuador_gerar_resposta, sensor_interpretar_mensagem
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
base_treino = carregar_base_unificada(DIR_DADOS)

kmeans = KMeansPuro(k=4, semente=42)
kmeans.treinar(base_treino)

apriori = AprioriTidPuro(suporte_min=0.15, confianca_min=0.70, max_tam=3)
apriori.treinar(base_treino)

qlearning = QLearningPuro(DIR_DADOS / "catalogo_produtos.json", DIR_DADOS / "q_table.json")


def carregar_sessao(session_id: str) -> AgenteCapilarEstado:
    if CAMINHO_SESSOES.is_file():
        todas = json.loads(CAMINHO_SESSOES.read_text(encoding="utf-8"))
        if session_id in todas:
            return AgenteCapilarEstado.from_dict(todas[session_id])
    return AgenteCapilarEstado()


def salvar_sessao(session_id: str, agente: AgenteCapilarEstado) -> None:
    todas = {}
    if CAMINHO_SESSOES.is_file():
        todas = json.loads(CAMINHO_SESSOES.read_text(encoding="utf-8"))
    todas[session_id] = agente.to_dict()
    CAMINHO_SESSOES.write_text(json.dumps(todas, indent=2, ensure_ascii=False), encoding="utf-8")


class ChatRequest(BaseModel):
    session_id: str
    mensagem: str


@app.post("/api/chat")
def conversar(req: ChatRequest):
    agente = carregar_sessao(req.session_id)
    agente.registrar_mensagem("user", req.mensagem)

    percepcao = sensor_interpretar_mensagem(req.mensagem, list(agente.historico))
    novos_sintomas = {
        col: getattr(percepcao, col)
        for col in CARACTERISTICAS
        if getattr(percepcao, col) is not None
    }
    agente.atualizar_estado(novos_sintomas)

    atualizacao_q = None
    if percepcao.intencao in ("feedback_positivo", "feedback_negativo") and agente.ultima_recomendacao:
        recompensa = 1.0 if percepcao.intencao == "feedback_positivo" else -1.0
        rec = agente.ultima_recomendacao
        atualizacao_q = qlearning.atualizar_q(rec["etapa"], rec["produto"]["id"], recompensa)

    resultado_kmeans = kmeans.classificar(agente.estado)
    regras_apriori = apriori.consultar(agente.estado)

    if not agente.pronto_para_recomendar() and not atualizacao_q:
        contexto = {
            "modo": "triagem",
            "checklist_atual": agente.estado,
            "perguntar_sobre": agente.sintomas_faltantes()[:2],
            "regras_apriori_sugeridas": regras_apriori,
        }
        recomendacao = None
    else:
        etapa, nota_intensidade = agente.definir_etapa_prioritaria(resultado_kmeans["intensidade_rotina"])
        recomendacao = qlearning.escolher_produto(etapa)
        agente.ultima_recomendacao = recomendacao
        contexto = {
            "modo": "recomendacao",
            "checklist_atual": agente.estado,
            "kmeans": resultado_kmeans,
            "etapa_prioritaria": etapa,
            "intensidade_rotina_0_a_5": nota_intensidade,
            "produto_escolhido_qlearning": recomendacao,
            "regras_apriori": regras_apriori,
            "atualizacao_q": atualizacao_q,
        }

    resposta_texto = atuador_gerar_resposta(contexto, list(agente.historico))
    agente.registrar_mensagem("assistant", resposta_texto)
    salvar_sessao(req.session_id, agente)

    return {
        "resposta": resposta_texto,
        "debug_ia": {
            "checklist": agente.estado,
            "historico_5_mensagens": list(agente.historico),
            "kmeans": resultado_kmeans,
            "regras_apriori": regras_apriori,
            "recomendacao": recomendacao,
            "q_table": qlearning.q_table,
            "atualizacao_q": atualizacao_q,
        },
    }