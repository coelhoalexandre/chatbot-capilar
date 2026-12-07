from collections import deque
from dados import CARACTERISTICAS


class AgenteCapilarEstado:
    def __init__(self):
        self.estado: dict[str, int | None] = {col: None for col in CARACTERISTICAS}
        self.origem: dict[str, str | None] = {col: None for col in CARACTERISTICAS}
        self.historico: deque[dict[str, str]] = deque(maxlen=6)
        self.recomendacoes_ativas: list[dict] = []
        self.consulta_encerrada: bool = False

    def registrar_mensagem(self, papel: str, texto: str) -> None:
        self.historico.append({"role": papel, "content": texto})

    def atualizar_estado(
        self,
        novos_sintomas: dict[str, int],
        origem: str = "observado",
    ) -> None:
        """origem: 'observado' | 'llm_inferido' | 'apriori' | 'regra_dominio' | 'regra_incremental'"""
        for col, nota in novos_sintomas.items():
            if col not in self.estado or nota is None:
                continue
            valor = max(0, min(5, int(nota)))
            atual = self.estado[col]
            origem_atual = self.origem[col]

            if atual is None:
                self.estado[col] = valor
                self.origem[col] = origem
                continue

            if origem == "observado":
                self.estado[col] = valor
                self.origem[col] = "observado"
                continue

            if origem_atual == "observado":
                continue

            if valor > atual:
                self.estado[col] = valor
                self.origem[col] = origem

    def corrigir_estado(self, correcoes: dict[str, int]) -> None:
        """Redução explícita (ex.: usuário disse que melhorou)."""
        for col, nota in correcoes.items():
            if col in self.estado and nota is not None:
                self.estado[col] = max(0, min(5, int(nota)))
                self.origem[col] = "observado"

    def sintomas_faltantes(self) -> list[str]:
        return [col for col, val in self.estado.items() if val is None]

    def pronto_para_recomendar(self) -> bool:
        preenchidos = sum(1 for val in self.estado.values() if val is not None)
        return preenchidos >= 2

    def sem_queixas(self) -> bool:
        preenchidos = [v for v in self.estado.values() if v is not None]
        return len(preenchidos) > 0 and all(v == 0 for v in preenchidos)

    def sintomas_a_perguntar(self, regras_apriori: list[dict], limite: int = 2) -> list[str]:
        faltantes = set(self.sintomas_faltantes())
        sugeridos: list[str] = []
        for regra in regras_apriori:
            for item in regra["consequente"]:
                col = item.split("_")[0]
                if col in faltantes and col not in sugeridos:
                    sugeridos.append(col)
        for col in faltantes:
            if col not in sugeridos:
                sugeridos.append(col)
        return sugeridos[:limite]

    def definir_etapa_prioritaria(self, intensidade_rotina: dict[str, float]) -> tuple[str, float]:
        etapa_max = max(intensidade_rotina, key=intensidade_rotina.get)
        nota_max = intensidade_rotina[etapa_max]
        if nota_max <= 1.75:
            return "MANTER_ROTINA", nota_max
        return etapa_max, nota_max

    def to_dict(self) -> dict:
        return {
            "estado": self.estado,
            "origem": self.origem,
            "historico": list(self.historico),
            "recomendacoes_ativas": self.recomendacoes_ativas,
            "consulta_encerrada": self.consulta_encerrada,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "AgenteCapilarEstado":
        agente = cls()
        agente.estado = dados.get("estado", {col: None for col in CARACTERISTICAS})
        agente.origem = dados.get("origem", {col: None for col in CARACTERISTICAS})
        agente.historico = deque(dados.get("historico", []), maxlen=6)
        agente.recomendacoes_ativas = dados.get("recomendacoes_ativas", [])
        agente.consulta_encerrada = dados.get("consulta_encerrada", False)
        return agente
