"""Pós-processamento com guardrails (sistema d).

1. Extrai o JSON (remove cercas markdown; se preciso, pega do primeiro '{' ao último '}').
2. Valida com Pydantic. Se falhar, sinaliza que precisa de nova tentativa.
3. Confere cada produto contra o cardápio:
   - nome igual após normalização (acento/caixa) ou muito parecido (>= 0.9): corrige para a grafia do cardápio;
   - senão, move o texto para `nao_encontrados` (o sistema nunca devolve produto inexistente).
4. Confere o tamanho contra os tamanhos do produto; se não existir, tenta normalizar, senão null.
"""
from __future__ import annotations

import json
from difflib import SequenceMatcher
from typing import Optional

from pydantic import ValidationError

from .schema import Cardapio, Pedido, normalizar, parse_saida


def extrair_json(texto: str) -> Optional[dict]:
    obj, _ = parse_saida(texto)
    if isinstance(obj, dict):
        return obj
    i, j = texto.find("{"), texto.rfind("}")
    if i == -1 or j <= i:
        return None
    try:
        obj = json.loads(texto[i : j + 1])
    except (json.JSONDecodeError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def _melhor_nome(produto: str, nomes: list[str]) -> Optional[str]:
    n = normalizar(produto)
    for nome in nomes:
        if normalizar(nome) == n:
            return nome
    melhor, score = None, 0.0
    for nome in nomes:
        s = SequenceMatcher(None, n, normalizar(nome)).ratio()
        if s > score:
            melhor, score = nome, s
    return melhor if score >= 0.9 else None


def validar_e_corrigir(texto: str, cardapio: Cardapio) -> tuple[Optional[Pedido], Optional[str], list[str]]:
    """Retorna (pedido corrigido | None, mensagem de erro para a nova tentativa | None, correções feitas)."""
    obj = extrair_json(texto)
    if obj is None:
        return None, "a resposta não continha um JSON válido", []
    try:
        pedido = Pedido.model_validate(obj)
    except ValidationError as e:
        msg = "; ".join(f"{'.'.join(map(str, err['loc']))}: {err['msg']}" for err in e.errors()[:5])
        return None, f"o JSON não segue o schema ({msg})", []

    nomes = cardapio.nomes()
    correcoes = []
    itens = []
    nao_enc = list(pedido.nao_encontrados)
    for it in pedido.itens:
        if it.produto not in nomes:
            novo = _melhor_nome(it.produto, nomes)
            if novo is None:
                nao_enc.append(it.produto)
                correcoes.append(f"produto fora do cardápio movido para nao_encontrados: {it.produto}")
                continue
            correcoes.append(f"produto corrigido: {it.produto} -> {novo}")
            it = it.model_copy(update={"produto": novo})
        tams = cardapio.tamanhos_de(it.produto)
        if it.tamanho is not None and it.tamanho not in tams:
            cand = [t for t in tams if normalizar(t).replace(" ", "") == normalizar(it.tamanho).replace(" ", "")]
            novo_t = cand[0] if cand else None
            correcoes.append(f"tamanho corrigido: {it.produto} {it.tamanho} -> {novo_t}")
            it = it.model_copy(update={"tamanho": novo_t})
        itens.append(it)
    return Pedido(itens=itens, nao_encontrados=nao_enc, observacao_geral=pedido.observacao_geral), None, correcoes


def mensagem_retentativa(erro: str) -> str:
    return (f"Sua resposta anterior é inválida: {erro}. Responda novamente APENAS com o JSON no formato pedido, "
            "usando somente produtos do cardápio.")


PEDIDO_VAZIO = Pedido(itens=[], nao_encontrados=[], observacao_geral=None)
