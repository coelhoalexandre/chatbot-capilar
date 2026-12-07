import json
import random
from pathlib import Path


class QLearningPuro:
    def __init__(self, caminho_catalogo: Path, caminho_qtable: Path, alpha: float = 0.1, gamma: float = 0.5, epsilon: float = 0.15):
        self.catalogo = json.loads(caminho_catalogo.read_text(encoding="utf-8"))
        self.caminho_qtable = caminho_qtable
        self.alpha = alpha     
        self.gamma = gamma      
        self.epsilon = epsilon  
        self.q_table = self._carregar_ou_inicializar()

    def _carregar_ou_inicializar(self) -> dict[str, dict[str, float]]:
        tabela = {}
        if self.caminho_qtable.is_file():
            tabela = json.loads(self.caminho_qtable.read_text(encoding="utf-8"))

        for estado, produtos in self.catalogo.items():
            ids_catalogo = {p["id"] for p in produtos}
            atuais = tabela.get(estado, {})
            tabela[estado] = {
                pid: atuais.get(pid, 0.0) for pid in ids_catalogo
            }
        self._salvar(tabela)
        return tabela

    def _salvar(self, tabela: dict) -> None:
        self.caminho_qtable.write_text(json.dumps(tabela, indent=2, ensure_ascii=False), encoding="utf-8")

    def escolher_produto(self, estado_etapa: str) -> dict:
        produtos = self.catalogo[estado_etapa]
        scores = self.q_table[estado_etapa]

        if random.random() < self.epsilon:
            escolhido = random.choice(produtos)
            modo = "exploracao"
        else:
            melhor_id = max(scores, key=scores.get)
            escolhido = next(p for p in produtos if p["id"] == melhor_id)
            modo = "explotacao"

        return {
            "etapa": estado_etapa,
            "produto": escolhido,
            "q_valor": scores[escolhido["id"]],
            "modo": modo,
        }

    def atualizar_q(self, estado_etapa: str, produto_id: str, recompensa: float) -> dict:
        """Equação exata do slide: Q(s,a) = (1 - alpha)*Q(s,a) + alpha*(r + gamma*max Q(t,a'))."""
        q_atual = self.q_table[estado_etapa][produto_id]
        # Estado seguinte é terminal (fim da consulta sobre esta queixa -> max Q(t,a') = 0)
        q_novo = round((1 - self.alpha) * q_atual + self.alpha * (recompensa + self.gamma * 0.0), 4)
        self.q_table[estado_etapa][produto_id] = q_novo
        self._salvar(self.q_table)
        return {"q_anterior": q_atual, "q_novo": q_novo, "recompensa": recompensa}
