from itertools import combinations
from dados import CARACTERISTICAS, TRATAMENTOS


def discretizar_nota(valor: int) -> str:
    """Discretização igual ao slide (ex: Renda = [0,1000] -> R1)."""
    if valor <= 1:
        return "BAIXO"
    if valor <= 3:
        return "MEDIO"
    return "ALTO"


class AprioriTidPuro:
    def __init__(self, suporte_min: float = 0.15, confianca_min: float = 0.70, max_tam: int = 3):
        self.suporte_min = suporte_min
        self.confianca_min = confianca_min
        self.max_tam = max_tam
        self.regras: list[dict] = []

    def treinar(self, base: list[dict]) -> None:
        n_total = len(base)
        # Passo 1 (Slide Apriori-Tid): Cria as listas de TIDs (TidLists) para tamanho 1
        tid_lists_1: dict[frozenset[str], set[int]] = {}
        for reg in base:
            tid = reg["ID"]
            for col in CARACTERISTICAS + TRATAMENTOS:
                item = f"{col}_{discretizar_nota(reg[col])}"
                tid_lists_1.setdefault(frozenset([item]), set()).add(tid)

        frequentes: dict[frozenset[str], set[int]] = {
            itemset: tids
            for itemset, tids in tid_lists_1.items()
            if len(tids) / n_total >= self.suporte_min
        }
        atual = dict(frequentes)
        k = 2

        while atual and k <= self.max_tam:
            # Passo 2 (Slide): Candidatos de tamanho N gerados por Igual Prefixo (ordem lexicográfica)
            chaves = sorted(tuple(sorted(c)) for c in atual.keys())
            proximo: dict[frozenset[str], set[int]] = {}

            for i in range(len(chaves)):
                for j in range(i + 1, len(chaves)):
                    c1, c2 = chaves[i], chaves[j]
                    if c1[:-1] == c2[:-1]:  # Igual Prefixo!
                        candidato = frozenset(c1) | frozenset(c2)
                        # Interseção das TidLists (Slide Apriori-Tid)
                        tids_intersecao = atual[frozenset(c1)] & atual[frozenset(c2)]
                        if len(tids_intersecao) / n_total >= self.suporte_min:
                            proximo[candidato] = tids_intersecao

            frequentes.update(proximo)
            atual = proximo
            k += 1

        # Passo 3 (Slide): Geração de regras SE Antecedente -> Consequente (suporte e confiança)
        self.regras = []
        for itemset, tids in frequentes.items():
            if len(itemset) < 2:
                continue
            suporte_ab = len(tids) / n_total
            itens_ordenados = sorted(itemset)
            for tam_ant in range(1, len(itens_ordenados)):
                for ant_tupla in combinations(itens_ordenados, tam_ant):
                    ant = frozenset(ant_tupla)
                    cons = itemset - ant
                    suporte_a = len(frequentes[ant]) / n_total
                    confianca = suporte_ab / suporte_a
                    if confianca >= self.confianca_min:
                        self.regras.append({
                            "antecedente": sorted(ant),
                            "consequente": sorted(cons),
                            "suporte": round(suporte_ab, 3),
                            "confianca": round(confianca, 3),
                        })

        self.regras.sort(key=lambda r: (r["confianca"], r["suporte"]), reverse=True)

    def consultar(self, checklist: dict[str, int | None], limite: int = 4) -> list[dict]:
        itens_usuario = {
            f"{col}_{discretizar_nota(val)}"
            for col, val in checklist.items()
            if val is not None
        }
        if not itens_usuario:
            return []

        aplicaveis = []
        for regra in self.regras:
            ant = set(regra["antecedente"])
            cons = set(regra["consequente"])
            # Todo o antecedente bate com o usuário e o consequente traz algo novo
            if ant.issubset(itens_usuario) and not cons.issubset(itens_usuario):
                aplicaveis.append(regra)
            if len(aplicaveis) >= limite:
                break
        return aplicaveis