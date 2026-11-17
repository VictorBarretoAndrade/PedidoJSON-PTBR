"""Gera os dados sintéticos (treino / validação / teste) de forma determinística.

Uso:
    python gerar_dados.py                      # tamanhos completos (4000/500/500)
    python gerar_dados.py --n-treino 600 --n-val 100 --n-teste 100   # MVP
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from pedidojson.gerador import gerar_split
from pedidojson.schema import Cardapio, Pedido, erros_contra_cardapio, normalizar


def validar(exemplos: list[dict]) -> None:
    """Todo rótulo precisa passar no schema e bater com o cardápio. Falha alto se não passar."""
    for ex in exemplos:
        c = Cardapio.model_validate(ex["cardapio"])
        p = Pedido.model_validate(ex["rotulo"])
        erros = erros_contra_cardapio(p, c)
        assert not erros, (ex["id"], erros)


def salvar_jsonl(caminho: Path, linhas: list[dict]) -> None:
    with caminho.open("w", encoding="utf-8") as f:
        for linha in linhas:
            f.write(json.dumps(linha, ensure_ascii=False) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-treino", type=int, default=4000)
    ap.add_argument("--n-val", type=int, default=500)
    ap.add_argument("--n-teste", type=int, default=500)
    ap.add_argument("--cardapios-treino", type=int, default=120)
    ap.add_argument("--cardapios-val", type=int, default=30)
    ap.add_argument("--cardapios-teste", type=int, default=30)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--saida", default="data")
    args = ap.parse_args()

    out = Path(args.saida)
    out.mkdir(parents=True, exist_ok=True)
    plano = {
        "treino": (args.n_treino, args.cardapios_treino),
        "validacao": (args.n_val, args.cardapios_val),
        "teste": (args.n_teste, args.cardapios_teste),
    }
    produtos_por_split: dict[str, set[str]] = {}
    pedidos_por_split: dict[str, set[str]] = {}
    stats = {}
    for split, (n, nc) in plano.items():
        exemplos, cardapios = gerar_split(split, n, nc, args.seed)
        por_id = {c["id"]: c for c in cardapios}
        for ex in exemplos:
            ex["cardapio"] = por_id[ex["cardapio_id"]]
        validar(exemplos)
        salvar_jsonl(out / f"sintetico_{split}.jsonl", exemplos)
        produtos_por_split[split] = {p["nome"] for c in cardapios for p in c["produtos"]}
        pedidos_por_split[split] = {normalizar(ex["pedido"]) for ex in exemplos}
        cats = Counter(ex["meta"]["categoria"] for ex in exemplos)
        flags = Counter(k for ex in exemplos for k, v in ex["meta"].items() if v is True)
        n_itens = sum(ex["meta"]["n_itens"] for ex in exemplos)
        stats[split] = {"exemplos": n, "cardapios": nc, "itens": n_itens, "categorias": dict(cats), "flags": dict(flags)}
        print(f"{split}: {n} exemplos, {nc} cardápios, {n_itens} itens; flags={dict(flags)}")

    # medidas de vazamento / generalização
    tr = produtos_por_split["treino"]
    for split in ("validacao", "teste"):
        novos = produtos_por_split[split] - tr
        stats[split]["produtos_distintos"] = len(produtos_por_split[split])
        stats[split]["produtos_nunca_vistos_no_treino"] = len(novos)
        inter = pedidos_por_split[split] & pedidos_por_split["treino"]
        stats[split]["pedidos_identicos_ao_treino"] = len(inter)
        print(f"{split}: {len(novos)}/{len(produtos_por_split[split])} produtos nunca vistos no treino; "
              f"{len(inter)} textos de pedido idênticos a algum do treino")
    (out / "estatisticas.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
