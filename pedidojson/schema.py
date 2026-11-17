"""Schema do pedido (Pydantic) e utilitários de validação.

O mesmo schema é usado para validar os dados gerados, as saídas dos modelos e as métricas.
"""
from __future__ import annotations

import json
import re
import unicodedata
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, ValidationError


# ---------------------------------------------------------------- schema
class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")

    produto: str = Field(min_length=1)
    quantidade: int = Field(ge=1)
    tamanho: Optional[str] = None
    adicionar: list[str] = Field(default_factory=list)
    remover: list[str] = Field(default_factory=list)
    observacao: Optional[str] = None


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")

    itens: list[Item]
    nao_encontrados: list[str]
    observacao_geral: Optional[str] = None


class ProdutoCardapio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nome: str = Field(min_length=1)
    tamanhos: list[str] = Field(default_factory=list)


class Cardapio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    produtos: list[ProdutoCardapio] = Field(min_length=1)

    def nomes(self) -> list[str]:
        return [p.nome for p in self.produtos]

    def tamanhos_de(self, nome: str) -> list[str]:
        for p in self.produtos:
            if p.nome == nome:
                return p.tamanhos
        return []


# ---------------------------------------------------------------- texto
def normalizar(s: str) -> str:
    """minúsculas, sem acento, espaços colapsados, sem pontuação nas pontas."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().strip()
    s = re.sub(r"\s+", " ", s)
    return s.strip(" .,;:!?\"'")


def pedido_para_json(p: Pedido) -> str:
    """Serialização canônica usada como alvo do treino (compacta, ordem do schema)."""
    return json.dumps(p.model_dump(), ensure_ascii=False, separators=(",", ":"))


# ---------------------------------------------------------------- validação
def erros_contra_cardapio(p: Pedido, c: Cardapio) -> list[str]:
    """Erros semânticos: produto fora do cardápio ou tamanho inexistente."""
    erros = []
    nomes = set(c.nomes())
    for i, it in enumerate(p.itens):
        if it.produto not in nomes:
            erros.append(f"itens[{i}].produto '{it.produto}' não está no cardápio")
            continue
        tams = c.tamanhos_de(it.produto)
        if it.tamanho is not None and it.tamanho not in tams:
            erros.append(f"itens[{i}].tamanho '{it.tamanho}' inválido para '{it.produto}' (válidos: {tams})")
    return erros


_FENCE = re.compile(r"^\s*```(?:json)?\s*(.*?)\s*```\s*$", re.S)


def parse_saida(texto: str) -> tuple[Optional[dict], Optional[Pedido]]:
    """Tenta interpretar a saída bruta de um modelo.

    Retorna (json_obj, pedido). `json_obj` é None se não for JSON válido;
    `pedido` é None se não aderir ao schema. Só remove cercas de markdown
    (```json ... ```); não procura JSON no meio de texto livre (isso é papel dos guardrails).
    """
    t = texto.strip()
    m = _FENCE.match(t)
    if m:
        t = m.group(1)
    try:
        obj = json.loads(t)
    except (json.JSONDecodeError, ValueError):
        return None, None
    if not isinstance(obj, dict):
        return obj, None
    try:
        return obj, Pedido.model_validate(obj)
    except ValidationError:
        return obj, None
