import csv
from pathlib import Path

CARACTERISTICAS = ["RESSECAMENTO", "POROSIDADE", "QUEBRA", "INELASTICIDADE", "FRIZZ", "ASPEREZA"]
TRATAMENTOS = ["NUTRIR", "REPARAR", "ACIDIFICAR"]


def carregar_csv_por_id(caminho: Path) -> dict[int, dict[str, int]]:
    registros = {}
    with caminho.open(mode="r", encoding="utf-8-sig") as arquivo:
        leitor = csv.DictReader(arquivo)
        for linha in leitor:
            limpa = {k.strip().upper(): int(float(v.strip())) for k, v in linha.items()}
            registros[limpa["ID"]] = limpa
    return registros


def carregar_base_unificada(dir_dados: Path) -> list[dict]:

    for nome in ("cabelos.csv", "tratamentos.csv"):
        if not (dir_dados / nome).is_file():
            raise FileNotFoundError(f"Arquivo obrigatório ausente: {dir_dados / nome}")

    cabelos = carregar_csv_por_id(dir_dados / "cabelos.csv")
    tratamentos = carregar_csv_por_id(dir_dados / "tratamentos.csv")

    ids_comuns = sorted(set(cabelos.keys()) & set(tratamentos.keys()))
    base = []
    for id_reg in ids_comuns:
        item = {"ID": id_reg}
        for col in CARACTERISTICAS:
            item[col] = cabelos[id_reg][col]
        for col in TRATAMENTOS:
            item[col] = tratamentos[id_reg][col]
        base.append(item)
    return base
