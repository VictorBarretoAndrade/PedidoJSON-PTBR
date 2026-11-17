"""Prompt único, compartilhado por treino, avaliação e app (para que os 4 sistemas vejam o mesmo texto)."""
from __future__ import annotations

from .schema import Cardapio, Pedido, pedido_para_json

SYSTEM = """Você é um extrator de pedidos de delivery. Você recebe o CARDÁPIO de um estabelecimento e o PEDIDO de um cliente em texto livre, e responde APENAS com um JSON válido, sem nenhum texto antes ou depois, neste formato:
{"itens":[{"produto":"<nome exato do cardápio>","quantidade":<inteiro>,"tamanho":"<tamanho do cardápio>" ou null,"adicionar":["..."],"remover":["..."],"observacao":"..." ou null}],"nao_encontrados":["..."],"observacao_geral":"..." ou null}

Regras:
1. "produto" deve ser copiado EXATAMENTE de um nome do cardápio. Nunca invente produtos.
2. Se o cliente pedir algo que não existe no cardápio, ou um termo genérico que serve para mais de um produto (ex.: "refri" quando há vários refrigerantes), coloque o texto que o cliente usou em "nao_encontrados".
3. "quantidade" é um inteiro ("duas" = 2, "meia dúzia" = 6). Se não for dita, use 1.
4. "tamanho": só se o produto tiver tamanhos no cardápio e o cliente disser qual; use exatamente a grafia do cardápio. Se não disser, null.
5. "remover": ingredientes que o cliente pediu para tirar ("sem cebola" → "cebola"). "adicionar": adicionais pedidos ("com bacon extra" → "bacon"). Use minúsculas.
6. "observacao": instrução do item que não é adicionar/remover (ex.: "bem passado"), inclusive modificações que valem só para parte das unidades ("um deles sem picles"). Senão, null.
7. "observacao_geral": instrução sobre o pedido como um todo (troco, entrega, talheres). Senão, null.
8. Liste os itens na ordem em que aparecem no pedido."""


def formatar_cardapio(c: Cardapio) -> str:
    linhas = []
    for p in c.produtos:
        if p.tamanhos:
            linhas.append(f"- {p.nome} (tamanhos: {', '.join(p.tamanhos)})")
        else:
            linhas.append(f"- {p.nome}")
    return "\n".join(linhas)


def mensagem_usuario(c: Cardapio, pedido: str) -> str:
    return f"CARDÁPIO:\n{formatar_cardapio(c)}\n\nPEDIDO:\n{pedido}"


def mensagens(c: Cardapio, pedido: str, few_shot: list[tuple[Cardapio, str, Pedido]] | None = None) -> list[dict]:
    msgs = [{"role": "system", "content": SYSTEM}]
    for fc, fp, fr in few_shot or []:
        msgs.append({"role": "user", "content": mensagem_usuario(fc, fp)})
        msgs.append({"role": "assistant", "content": pedido_para_json(fr)})
    msgs.append({"role": "user", "content": mensagem_usuario(c, pedido)})
    return msgs
