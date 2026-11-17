"""Valida o formato do teste real escrito à mão (data/teste_real.jsonl + data/teste_real_cardapios.json).

Checa: JSON por linha, campos obrigatórios, ids únicos, cardápio existente, rótulo no schema Pydantic,
produtos e tamanhos existentes no cardápio, e se algum pedido é idêntico a um do treino sintético.

Uso:
    python validar_teste_real.py
    python validar_teste_real.py --arquivo data/teste_real_template.jsonl --cardapios data/teste_real_cardapios_template.json
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from pedidojson.dados import ler_jsonl
from pedidojson.schema import Cardapio, Pedido, erros_contra_cardapio, normalizar


def validar(arquivo: Path, cardapios: Path, treino: Path | None) -> list[str]:
    problemas = []
    cards = {}
    if cardapios.exists():
        for i, c in enumerate(json.loads(cardapios.read_text(encoding="utf-8"))):
            try:
                cc = Cardapio.model_validate(c)
            except ValidationError as e:
                problemas.append(f"cardápio #{i}: {e.errors()[0]['msg']}")
                continue
            if cc.id in cards:
                problemas.append(f"cardápio com id repetido: {cc.id}")
            nomes = cc.nomes()
            if len(set(nomes)) != len(nomes):
                problemas.append(f"cardápio {cc.id}: produto repetido")
            cards[cc.id] = cc
    try:
        linhas = ler_jsonl(arquivo)
    except ValueError as e:
        return [str(e)]
    ids = Counter(l.get("id") for l in linhas)
    for i, n in ids.items():
        if n > 1:
            problemas.append(f"id repetido: {i}")
    textos_treino = set()
    if treino and treino.exists():
        textos_treino = {normalizar(l["pedido"]) for l in ler_jsonl(treino)}
    n_validos = 0
    for l in linhas:
        lid = l.get("id", "?")
        faltando = [k for k in ("id", "pedido", "rotulo") if k not in l]
        if faltando:
            problemas.append(f"{lid}: faltam campos {faltando}")
            continue
        if "cardapio" in l:
            try:
                card = Cardapio.model_validate(l["cardapio"])
            except ValidationError as e:
                problemas.append(f"{lid}: cardápio embutido inválido ({e.errors()[0]['msg']})")
                continue
        elif l.get("cardapio_id") in cards:
            card = cards[l["cardapio_id"]]
        else:
            problemas.append(f"{lid}: cardapio_id '{l.get('cardapio_id')}' não encontrado")
            continue
        try:
            rot = Pedido.model_validate(l["rotulo"])
        except ValidationError as e:
            problemas.append(f"{lid}: rótulo fora do schema: " + "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors()[:3]))
            continue
        for err in erros_contra_cardapio(rot, card):
            problemas.append(f"{lid}: {err}")
        if not l["pedido"].strip():
            problemas.append(f"{lid}: pedido vazio")
        if normalizar(l["pedido"]) in textos_treino:
            problemas.append(f"{lid}: texto idêntico a um pedido do treino sintético")
        if not l.get("_exemplo"):
            n_validos += 1
    print(f"{len(linhas)} linhas lidas, {n_validos} pedidos reais (sem contar exemplos), {len(cards)} cardápios.")
    return problemas


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arquivo", default="data/teste_real.jsonl")
    ap.add_argument("--cardapios", default="data/teste_real_cardapios.json")
    ap.add_argument("--treino", default="data/sintetico_treino.jsonl")
    args = ap.parse_args()
    problemas = validar(Path(args.arquivo), Path(args.cardapios), Path(args.treino))
    for p in problemas:
        print("ERRO:", p)
    if problemas:
        sys.exit(1)
    print("OK: formato válido.")


if __name__ == "__main__":
    main()
