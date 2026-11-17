"""Leitura dos arquivos de dados (sintéticos e teste real)."""
from __future__ import annotations

import json
from pathlib import Path

from .schema import Cardapio, Pedido


def ler_jsonl(caminho: str | Path) -> list[dict]:
    linhas = []
    with open(caminho, encoding="utf-8") as f:
        for n, linha in enumerate(f, 1):
            linha = linha.strip()
            if linha and not linha.startswith("//"):
                try:
                    linhas.append(json.loads(linha))
                except json.JSONDecodeError as e:
                    raise ValueError(f"{caminho}:{n}: JSON inválido ({e})") from e
    return linhas


def carregar_exemplos(caminho: str | Path, cardapios_path: str | Path | None = None) -> list[dict]:
    """Retorna exemplos com `cardapio` (Cardapio), `pedido` (str) e `rotulo` (Pedido).

    O cardápio pode vir embutido em cada linha (`cardapio`) ou por referência (`cardapio_id`)
    a um arquivo JSON com a lista de cardápios (formato do teste real).
    """
    brutos = ler_jsonl(caminho)
    por_id = {}
    if cardapios_path and Path(cardapios_path).exists():
        for c in json.loads(Path(cardapios_path).read_text(encoding="utf-8")):
            por_id[c["id"]] = c
    out = []
    for ex in brutos:
        if ex.get("_exemplo"):
            continue  # linhas de exemplo do template não contam
        card = ex.get("cardapio") or por_id[ex["cardapio_id"]]
        out.append({
            "id": ex["id"],
            "cardapio": Cardapio.model_validate(card),
            "pedido": ex["pedido"],
            "rotulo": Pedido.model_validate(ex["rotulo"]),
            "meta": ex.get("meta", {}),
        })
    return out
