from collections import deque
from dados import CARACTERISTICAS


class AgenteCapilarEstado:
    def __init__(self):
        self.estado: dict[str, int | None] = {col: None for col in CARACTERISTICAS}
        self.historico: deque[dict[str, str]] = deque(maxlen=5)
        self.ultima_recomendacao: dict | None = None

    def registrar_mensagem(self, papel: str, texto: str) -> None:
        self.historico.append({"role": papel, "content": texto})

    def atualizar_estado(self, novos_sintomas: dict[str, int]) -> None:
        for col, nota in novos_sintomas.items():
            if col in self.estado and nota is not None:
                self.estado[col] = max(0, min(5, int(nota)))

    def sintomas_faltantes(self) -> list[str]:
        return [col for col, val in self.estado.items() if val is None]

    def pronto_para_recomendar(self) -> bool:
        preenchidos = sum(1 for val in self.estado.values() if val is not None)
        return preenchidos >= 2

    def definir_etapa_prioritaria(self, intensidade_rotina: dict[str, float]) -> tuple[str, float]:
        etapa_max = max(intensidade_rotina, key=intensidade_rotina.get)
        nota_max = intensidade_rotina[etapa_max]
        if nota_max <= 1.0:
            return "MANTER_ROTINA", nota_max
        return etapa_max, nota_max

    def to_dict(self) -> dict:
        return {
            "estado": self.estado,
            "historico": list(self.historico),
            "ultima_recomendacao": self.ultima_recomendacao,
        }

    @classmethod
    def from_dict(cls, dados: dict) -> "AgenteCapilarEstado":
        agente = cls()
        agente.estado = dados.get("estado", {col: None for col in CARACTERISTICAS})
        agente.historico = deque(dados.get("historico", []), maxlen=5)
        agente.ultima_recomendacao = dados.get("ultima_recomendacao")
        return agente