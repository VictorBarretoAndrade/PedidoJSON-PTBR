import pytest
from pydantic import ValidationError

from pedidojson.schema import Cardapio, Pedido, erros_contra_cardapio, normalizar, parse_saida, pedido_para_json

CARD = Cardapio.model_validate({
    "id": "t",
    "produtos": [
        {"nome": "X-Burguer"},
        {"nome": "Batata Frita", "tamanhos": ["P", "M", "G"]},
        {"nome": "Coca-Cola Zero Lata"},
    ],
})

OK = {
    "itens": [
        {"produto": "X-Burguer", "quantidade": 2, "tamanho": None, "adicionar": [], "remover": ["cebola"], "observacao": "um deles sem picles"},
        {"produto": "Batata Frita", "quantidade": 1, "tamanho": "G", "adicionar": [], "remover": [], "observacao": None},
    ],
    "nao_encontrados": [],
    "observacao_geral": None,
}


def test_pedido_valido():
    p = Pedido.model_validate(OK)
    assert p.itens[0].quantidade == 2
    assert erros_contra_cardapio(p, CARD) == []


def test_campo_extra_e_rejeitado():
    with pytest.raises(ValidationError):
        Pedido.model_validate({**OK, "total": 10})


def test_quantidade_tem_de_ser_positiva():
    ruim = {**OK, "itens": [{**OK["itens"][0], "quantidade": 0}]}
    with pytest.raises(ValidationError):
        Pedido.model_validate(ruim)


def test_produto_fora_do_cardapio_e_tamanho_invalido():
    p = Pedido.model_validate({
        "itens": [
            {"produto": "Pizza", "quantidade": 1},
            {"produto": "Batata Frita", "quantidade": 1, "tamanho": "GG"},
        ],
        "nao_encontrados": [],
    })
    erros = erros_contra_cardapio(p, CARD)
    assert len(erros) == 2


def test_parse_saida_aceita_cerca_markdown():
    txt = "```json\n" + pedido_para_json(Pedido.model_validate(OK)) + "\n```"
    obj, p = parse_saida(txt)
    assert obj is not None and p is not None


def test_parse_saida_rejeita_texto_em_volta():
    obj, p = parse_saida("Claro! Aqui está: " + pedido_para_json(Pedido.model_validate(OK)))
    assert obj is None and p is None


def test_parse_saida_json_fora_do_schema():
    obj, p = parse_saida('{"itens": "nada"}')
    assert obj is not None and p is None


def test_serializacao_ida_e_volta():
    p = Pedido.model_validate(OK)
    _, p2 = parse_saida(pedido_para_json(p))
    assert p2 == p


def test_normalizar():
    assert normalizar("  Açaí  GRANDE! ") == "acai grande"
