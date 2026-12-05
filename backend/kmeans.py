import math
import random
from dados import CARACTERISTICAS, TRATAMENTOS


def distancia_euclidiana(ponto_a: list[float], ponto_b: list[float], indices: list[int] | None = None) -> float:
    """Fórmula dos slides: raiz da soma das diferenças ao quadrado."""
    if indices is None:
        indices = list(range(len(ponto_a)))
    soma = 0.0
    for i in indices:
        diferenca = ponto_a[i] - ponto_b[i]
        soma += diferenca * diferenca
    return math.sqrt(soma)


class KMeansPuro:
    def __init__(self, k: int = 4, max_iter: int = 100, semente: int = 42):
        self.k = k
        self.max_iter = max_iter
        self.semente = semente
        self.centroides: list[list[float]] = []
        self.perfis_tratamento: list[dict[str, float]] = []
        self.tamanhos_clusters: list[int] = []

    def treinar(self, base: list[dict]) -> None:
        rng = random.Random(self.semente)
        vetores = [[float(reg[col]) for col in CARACTERISTICAS] for reg in base]

        # Passo 1 (Slide): Escolha aleatória de K pontos como centroides iniciais
        indices_iniciais = rng.sample(range(len(vetores)), self.k)
        self.centroides = [list(vetores[i]) for i in indices_iniciais]
        atribuicoes = [-1] * len(vetores)

        for _ in range(self.max_iter):
            mudou = False
            grupos_indices: list[list[int]] = [[] for _ in range(self.k)]

            # Passo 2 (Slide): Calcula distâncias e atribui cada ponto ao centroide mais próximo
            for idx_ponto, ponto in enumerate(vetores):
                melhor_c = 0
                menor_dist = float("inf")
                for idx_c, centroide in enumerate(self.centroides):
                    dist = distancia_euclidiana(ponto, centroide)
                    if dist < menor_dist:
                        menor_dist = dist
                        melhor_c = idx_c

                if atribuicoes[idx_ponto] != melhor_c:
                    atribuicoes[idx_ponto] = melhor_c
                    mudou = True
                grupos_indices[melhor_c].append(idx_ponto)

            if not mudou:
                break

            # Passo 3 (Slide): Recalcula o centroide de cada grupo pela média
            dimensoes = len(CARACTERISTICAS)
            for idx_c in range(self.k):
                membros = grupos_indices[idx_c]
                if membros:
                    self.centroides[idx_c] = [
                        sum(vetores[i][d] for i in membros) / len(membros)
                        for d in range(dimensoes)
                    ]

        # Calcula a intensidade média de rotina (NUTRIR, REPARAR, ACIDIFICAR) de cada cluster
        self.perfis_tratamento = []
        self.tamanhos_clusters = []
        for idx_c in range(self.k):
            membros = [i for i, c in enumerate(atribuicoes) if c == idx_c]
            self.tamanhos_clusters.append(len(membros))
            medias_trat = {}
            for trat in TRATAMENTOS:
                medias_trat[trat] = round(
                    sum(base[i][trat] for i in membros) / max(1, len(membros)), 2
                )
            self.perfis_tratamento.append(medias_trat)

    def classificar(self, checklist: dict[str, int | None]) -> dict:
        indices_informados = [
            i for i, col in enumerate(CARACTERISTICAS) if checklist.get(col) is not None
        ]
        if not indices_informados:
            indices_informados = list(range(len(CARACTERISTICAS)))

        ponto_usuario = [
            float(checklist[col]) if checklist.get(col) is not None else 0.0
            for col in CARACTERISTICAS
        ]

        distancias = []
        for idx_c, centroide in enumerate(self.centroides):
            d = distancia_euclidiana(ponto_usuario, centroide, indices_informados)
            distancias.append({"cluster": idx_c, "distancia": round(d, 3)})

        ordenado = sorted(distancias, key=lambda x: x["distancia"])
        vencedor = ordenado[0]["cluster"]
        return {
            "cluster_vencedor": vencedor,
            "distancias": distancias,
            "intensidade_rotina": self.perfis_tratamento[vencedor],
            "centroide": dict(zip(CARACTERISTICAS, [round(v, 2) for v in self.centroides[vencedor]])),
        }