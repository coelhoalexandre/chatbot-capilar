from itertools import combinations
from dados import CARACTERISTICAS, TRATAMENTOS
from collections import defaultdict


FAIXAS_POR_COLUNA = {
    "RESSECAMENTO": [f">={n}" for n in range(1, 6)],
    "POROSIDADE": [f">={n}" for n in range(1, 6)],
    "QUEBRA": [f">={n}" for n in range(1, 6)],
    "INELASTICIDADE": [f">={n}" for n in range(1, 6)],
    "FRIZZ": [f">={n}" for n in range(1, 6)],
    "ASPEREZA": [f">={n}" for n in range(1, 6)],
}


def _valor_satisfaz_faixa(valor: int, faixa: str) -> bool:
    if faixa.startswith(">="):
        return valor >= int(faixa[2:])
    if faixa.startswith("<="):
        return valor <= int(faixa[2:])
    return False


def _faixa_para_valor_minimo(faixa: str) -> int | None:
    if faixa.startswith(">="):
        return int(faixa[2:])
    return None


def _item_coluna_faixa(col: str, faixa: str) -> str:
    return f"{col}_{faixa}"


def enriquecer_com_faixas(reg: dict) -> dict:
    """Cria colunas auxiliares para cada faixa possível de cada característica."""
    novo = dict(reg)
    for col, faixas in FAIXAS_POR_COLUNA.items():
        valor = reg[col]
        for faixa in faixas:
            novo[f"{col}_{faixa}"] = "SIM" if _valor_satisfaz_faixa(valor, faixa) else "NAO"
    return novo


class AprioriTidPuro:
    def __init__(self, suporte_min: float = 0.85, confianca_min: float = 0.70, max_tam: int = 4):
        self.suporte_min = suporte_min
        self.confianca_min = confianca_min
        self.max_tam = max_tam
        self.regras: list[dict] = []
        self.base_enriquecida: list[dict] = []
        self._cache_linhas: dict[tuple, list[dict]] = {}

    def treinar(self, base: list[dict]) -> None:
        self.base_enriquecida = [enriquecer_com_faixas(reg) for reg in base]
        n_total = len(self.base_enriquecida)
        self._cache_linhas = {}

        tid_lists_1: dict[frozenset[str], set[int]] = {}
        for reg in self.base_enriquecida:
            tid = reg["ID"]
            for col in CARACTERISTICAS + TRATAMENTOS:
                if col in FAIXAS_POR_COLUNA:
                    for faixa in FAIXAS_POR_COLUNA[col]:
                        if reg[f"{col}_{faixa}"] == "SIM":
                            item = _item_coluna_faixa(col, faixa)
                            tid_lists_1.setdefault(frozenset([item]), set()).add(tid)
                else:
                    item = f"{col}_{reg[col]}"
                    tid_lists_1.setdefault(frozenset([item]), set()).add(tid)

        frequentes: dict[frozenset[str], set[int]] = {
            itemset: tids
            for itemset, tids in tid_lists_1.items()
            if len(tids) / n_total >= self.suporte_min
        }
        atual = dict(frequentes)
        k = 2

        while atual and k <= self.max_tam:
            chaves = sorted(tuple(sorted(c)) for c in atual.keys())
            proximo: dict[frozenset[str], set[int]] = {}
            for i in range(len(chaves)):
                for j in range(i + 1, len(chaves)):
                    c1, c2 = chaves[i], chaves[j]
                    if c1[:-1] == c2[:-1]:
                        candidato = frozenset(c1) | frozenset(c2)
                        tids_intersecao = atual[frozenset(c1)] & atual[frozenset(c2)]
                        if len(tids_intersecao) / n_total >= self.suporte_min:
                            proximo[candidato] = tids_intersecao
            frequentes.update(proximo)
            atual = proximo
            k += 1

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
                    tids_a = frequentes.get(ant, set())
                    if not tids_a:
                        continue
                    suporte_a = len(tids_a) / n_total
                    confianca = suporte_ab / suporte_a
                    if confianca >= self.confianca_min:
                        self.regras.append({
                            "antecedente": sorted(ant),
                            "consequente": sorted(cons),
                            "suporte": round(suporte_ab, 3),
                            "confianca": round(confianca, 3),
                        })

        self.regras.sort(key=lambda r: (r["confianca"], r["suporte"]), reverse=True)

    def _checklist_para_itens(self, checklist: dict[str, int | None]) -> set[str]:
        itens = set()
        for col, val in checklist.items():
            if val is None or col not in FAIXAS_POR_COLUNA:
                continue
            for faixa in FAIXAS_POR_COLUNA[col]:
                if _valor_satisfaz_faixa(val, faixa):
                    itens.add(_item_coluna_faixa(col, faixa))
        return itens

    def _registro_satisfaz_antecedente(self, reg: dict, ant: list[str]) -> bool:
        for item in ant:
            col, faixa = item.split("_", 1)
            if col in FAIXAS_POR_COLUNA:
                if reg[f"{col}_{faixa}"] != "SIM":
                    return False
            else:
                if str(reg.get(col)) != faixa:
                    return False
        return True

    def _linhas_do_antecedente(self, antecedente: list[str]) -> list[dict]:
        chave = tuple(antecedente)
        if chave in self._cache_linhas:
            return self._cache_linhas[chave]
        linhas = [
            r for r in self.base_enriquecida
            if self._registro_satisfaz_antecedente(r, antecedente)
        ]
        self._cache_linhas[chave] = linhas
        return linhas

    def _faixa_mais_provavel(self, antecedente: list[str], col: str) -> dict | None:
        """Retorna a faixa '>=N' de maior N tal que P(col >= N | antecedente) >= confianca_min."""
        if col not in FAIXAS_POR_COLUNA:
            return None
        linhas = self._linhas_do_antecedente(antecedente)
        if not linhas:
            return None

        melhor: dict | None = None
        for faixa in FAIXAS_POR_COLUNA[col]:
            if not faixa.startswith(">="):
                continue
            n = int(faixa[2:])
            contagem = sum(1 for r in linhas if r[col] >= n)
            conf = contagem / len(linhas)
            if conf >= self.confianca_min:
                if melhor is None or n > melhor["valor_minimo"]:
                    melhor = {
                        "faixa": faixa,
                        "valor_minimo": n,
                        "confianca": round(conf, 3),
                    }
        return melhor

    def consultar(self, checklist: dict[str, int | None], limite: int = 4) -> list[dict]:
        itens_usuario = self._checklist_para_itens(checklist)
        if not itens_usuario:
            return []

        aplicaveis = []
        for regra in self.regras:
            ant = set(regra["antecedente"])
            cons = set(regra["consequente"])

            if not ant.issubset(itens_usuario):
                continue

            cons_por_coluna: dict[str, list[str]] = defaultdict(list)
            for item in cons:
                col, faixa = item.split("_", 1)
                if col in FAIXAS_POR_COLUNA:
                    cons_por_coluna[col].append(faixa)
                elif col in TRATAMENTOS:
                    cons_por_coluna[col].append(faixa)

            if not cons_por_coluna:
                continue

            ja_satisfeito = all(
                all(_valor_satisfaz_faixa(checklist.get(col, 0) or 0, f) for f in faixas)
                for col, faixas in cons_por_coluna.items()
                if col in FAIXAS_POR_COLUNA
            )
            if ja_satisfeito:
                continue

            regra_copia = dict(regra)
            inferidos: dict[str, dict] = {}
            for col, faixas in cons_por_coluna.items():
                if col in FAIXAS_POR_COLUNA:
                    faixa_info = self._faixa_mais_provavel(regra["antecedente"], col)
                    if faixa_info:
                        inferidos[col] = {
                            **faixa_info,
                            "regra": f"{regra['antecedente']} -> {regra['consequente']}",
                        }
            if inferidos:
                regra_copia["inferidos"] = inferidos
                aplicaveis.append(regra_copia)

            if len(aplicaveis) >= limite:
                break

        return aplicaveis

    def inferir(
        self,
        checklist: dict[str, int | None],
        limite: int = 4,
    ) -> dict[str, dict]:
        """Retorna {coluna: {faixa, valor_minimo, confianca}} para sintomas faltantes."""
        regras = self.consultar(checklist, limite=limite)
        inferidos: dict[str, dict] = {}
        for regra in regras:
            for col, info in regra.get("inferidos", {}).items():
                if checklist.get(col) is not None:
                    continue
                atual = inferidos.get(col)
                if atual is None or info["valor_minimo"] > atual["valor_minimo"]:
                    inferidos[col] = info
        return inferidos
