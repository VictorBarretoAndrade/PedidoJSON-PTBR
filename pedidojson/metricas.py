"""Métricas de avaliação. Todas partem do schema Pydantic (schema.py).

Definições (também documentadas no README):
- JSON válido: a saída, após remover cercas ```json```, é um JSON parseável.
- Aderência ao schema: o JSON valida no modelo Pydantic `Pedido` (sem campos extras, tipos certos).
- Item: chave (produto, quantidade, tamanho, {adicionar}, {remover}); strings de modificação são
  comparadas normalizadas (minúsculas, sem acento). `observacao` não entra na chave (texto livre).
  Contagem micro com multiconjuntos. Saída fora do schema conta como zero itens previstos.
- Acerto exato: multiconjunto de itens igual E `nao_encontrados` casando um-a-um com o ouro.
- `nao_encontrados`: casamento aproximado (texto normalizado igual, um contido no outro, ou similaridade >= 0.8).
- Alucinação: itens previstos cujo `produto` não é um nome do cardápio / total de itens previstos.
"""
from __future__ import annotations

from collections import Counter
from difflib import SequenceMatcher
from typing import Optional

from .schema import Cardapio, Item, Pedido, normalizar


def chave_item(it: Item) -> tuple:
    return (
        it.produto,
        it.quantidade,
        it.tamanho,
        frozenset(normalizar(a) for a in it.adicionar),
        frozenset(normalizar(r) for r in it.remover),
    )


def _parecidos(a: str, b: str) -> bool:
    a, b = normalizar(a), normalizar(b)
    if not a or not b:
        return False
    return a == b or a in b or b in a or SequenceMatcher(None, a, b).ratio() >= 0.8


def casar_nao_encontrados(pred: list[str], ouro: list[str]) -> int:
    """Número de pares casados (guloso, um-a-um)."""
    livres = list(pred)
    n = 0
    for g in ouro:
        for i, p in enumerate(livres):
            if _parecidos(p, g):
                n += 1
                livres.pop(i)
                break
    return n


def contagens_itens(pred: Optional[Pedido], ouro: Pedido) -> tuple[int, int, int]:
    """(verdadeiros positivos, falsos positivos, falsos negativos) por item."""
    cg = Counter(chave_item(i) for i in ouro.itens)
    cp = Counter(chave_item(i) for i in pred.itens) if pred else Counter()
    tp = sum((cg & cp).values())
    return tp, sum(cp.values()) - tp, sum(cg.values()) - tp


def acerto_exato(pred: Optional[Pedido], ouro: Pedido) -> bool:
    if pred is None:
        return False
    if Counter(chave_item(i) for i in pred.itens) != Counter(chave_item(i) for i in ouro.itens):
        return False
    m = casar_nao_encontrados(pred.nao_encontrados, ouro.nao_encontrados)
    return m == len(ouro.nao_encontrados) == len(pred.nao_encontrados)


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def agregar(resultados: list[dict]) -> dict:
    """`resultados`: lista de dicts com chaves json_ok, pred (Pedido|None), ouro (Pedido), cardapio (Cardapio)."""
    n = len(resultados)
    tp = fp = fn = 0
    tp_p = fp_p = fn_p = 0
    itens_prev = aluc = 0
    ne_ouro = ne_casados = ne_prev = 0
    obs_g_ok = 0
    exatos = json_ok = schema_ok = 0
    for r in resultados:
        pred: Optional[Pedido] = r["pred"]
        ouro: Pedido = r["ouro"]
        card: Cardapio = r["cardapio"]
        json_ok += r["json_ok"]
        schema_ok += pred is not None
        exatos += acerto_exato(pred, ouro)
        a, b, c = contagens_itens(pred, ouro)
        tp, fp, fn = tp + a, fp + b, fn + c
        # só produto (diagnóstico)
        cg = Counter(i.produto for i in ouro.itens)
        cp = Counter(i.produto for i in pred.itens) if pred else Counter()
        t = sum((cg & cp).values())
        tp_p, fp_p, fn_p = tp_p + t, fp_p + sum(cp.values()) - t, fn_p + sum(cg.values()) - t
        nomes = set(card.nomes())
        if pred:
            itens_prev += len(pred.itens)
            aluc += sum(i.produto not in nomes for i in pred.itens)
            ne_prev += len(pred.nao_encontrados)
        ne_ouro += len(ouro.nao_encontrados)
        ne_casados += casar_nao_encontrados(pred.nao_encontrados, ouro.nao_encontrados) if pred else 0
        pg = pred.observacao_geral if pred else None
        obs_g_ok += (pg is None) == (ouro.observacao_geral is None)
    p, rc, f = _prf(tp, fp, fn)
    pp, rp, fpp = _prf(tp_p, fp_p, fn_p)
    return {
        "n": n,
        "json_valido": json_ok / n,
        "schema_ok": schema_ok / n,
        "acerto_exato": exatos / n,
        "item_precisao": p,
        "item_recall": rc,
        "item_f1": f,
        "produto_f1": fpp,
        "alucinacao": aluc / itens_prev if itens_prev else 0.0,
        "itens_previstos": itens_prev,
        "nao_enc_recall": ne_casados / ne_ouro if ne_ouro else float("nan"),
        "nao_enc_precisao": ne_casados / ne_prev if ne_prev else float("nan"),
        "nao_enc_total_ouro": ne_ouro,
        "obs_geral_presenca": obs_g_ok / n,
    }


# ------------------------------------------------------------------ tipos de erro
def tipos_de_erro(pred: Optional[Pedido], ouro: Pedido, card: Cardapio, json_ok: bool) -> list[str]:
    if not json_ok:
        return ["json inválido"]
    if pred is None:
        return ["fora do schema"]
    tipos = []
    nomes = set(card.nomes())
    if any(i.produto not in nomes for i in pred.itens):
        tipos.append("produto alucinado")
    por_prod_o: dict[str, list[Item]] = {}
    por_prod_p: dict[str, list[Item]] = {}
    for i in ouro.itens:
        por_prod_o.setdefault(i.produto, []).append(i)
    for i in pred.itens:
        por_prod_p.setdefault(i.produto, []).append(i)
    if set(por_prod_o) - set(por_prod_p):
        tipos.append("item faltando")
    if {k for k in set(por_prod_p) - set(por_prod_o) if k in nomes}:
        tipos.append("item a mais / produto errado")
    for prod in set(por_prod_o) & set(por_prod_p):
        o, p = por_prod_o[prod], por_prod_p[prod]
        if sorted(x.quantidade for x in o) != sorted(x.quantidade for x in p):
            tipos.append("quantidade")
        if sorted(str(x.tamanho) for x in o) != sorted(str(x.tamanho) for x in p):
            tipos.append("tamanho")
        mo = sorted((sorted(normalizar(a) for a in x.adicionar), sorted(normalizar(a) for a in x.remover)) for x in o)
        mp = sorted((sorted(normalizar(a) for a in x.adicionar), sorted(normalizar(a) for a in x.remover)) for x in p)
        if mo != mp:
            tipos.append("modificação (adicionar/remover)")
    m = casar_nao_encontrados(pred.nao_encontrados, ouro.nao_encontrados)
    if not (m == len(ouro.nao_encontrados) == len(pred.nao_encontrados)):
        tipos.append("nao_encontrados (fora do cardápio / ambíguo)")
    return sorted(set(tipos)) or ["outro"]
