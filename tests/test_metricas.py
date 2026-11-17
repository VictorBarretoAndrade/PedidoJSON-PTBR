import math

from pedidojson.guardrails import validar_e_corrigir
from pedidojson.metricas import acerto_exato, agregar, casar_nao_encontrados, contagens_itens, tipos_de_erro
from pedidojson.schema import Cardapio, Pedido, pedido_para_json

CARD = Cardapio.model_validate({
    "id": "t",
    "produtos": [
        {"nome": "X-Burguer"},
        {"nome": "Batata Frita", "tamanhos": ["P", "M", "G"]},
        {"nome": "Coca-Cola Zero Lata"},
        {"nome": "Açaí Tradicional", "tamanhos": ["300ml", "500ml"]},
    ],
})


def item(prod, q=1, tam=None, add=(), rem=(), obs=None):
    return {"produto": prod, "quantidade": q, "tamanho": tam, "adicionar": list(add), "remover": list(rem), "observacao": obs}


def ped(itens, ne=(), og=None):
    return Pedido.model_validate({"itens": itens, "nao_encontrados": list(ne), "observacao_geral": og})


OURO = ped([item("X-Burguer", 2, rem=["cebola"]), item("Batata Frita", 1, "G"), item("Coca-Cola Zero Lata", 2)], ne=["suco de laranja"])


def r(pred, ouro=OURO, json_ok=True):
    return {"json_ok": json_ok, "pred": pred, "ouro": ouro, "cardapio": CARD}


def test_predicao_perfeita():
    m = agregar([r(OURO)])
    assert m["acerto_exato"] == 1 and m["item_f1"] == 1 and m["alucinacao"] == 0 and m["nao_enc_recall"] == 1


def test_ordem_e_caixa_das_modificacoes_nao_importam():
    p = ped([item("Coca-Cola Zero Lata", 2), item("X-Burguer", 2, rem=["Cebola"]), item("Batata Frita", 1, "G")], ne=["Suco de Laranja"])
    assert acerto_exato(p, OURO)


def test_quantidade_errada_conta_fp_e_fn():
    p = ped([item("X-Burguer", 1, rem=["cebola"]), item("Batata Frita", 1, "G"), item("Coca-Cola Zero Lata", 2)], ne=["suco de laranja"])
    assert contagens_itens(p, OURO) == (2, 1, 1)
    assert not acerto_exato(p, OURO)
    assert "quantidade" in tipos_de_erro(p, OURO, CARD, True)


def test_observacao_nao_entra_na_chave_do_item():
    p = ped([item("X-Burguer", 2, rem=["cebola"], obs="bem passado"), item("Batata Frita", 1, "G"), item("Coca-Cola Zero Lata", 2)], ne=["suco de laranja"])
    assert acerto_exato(p, OURO)


def test_alucinacao():
    p = ped([item("X-Salada", 2), item("Batata Frita", 1, "G")])
    m = agregar([r(p)])
    assert m["alucinacao"] == 0.5
    assert "produto alucinado" in tipos_de_erro(p, OURO, CARD, True)


def test_saida_invalida_conta_como_zero_itens():
    m = agregar([r(None, json_ok=False)])
    assert m["json_valido"] == 0 and m["schema_ok"] == 0 and m["item_recall"] == 0 and m["acerto_exato"] == 0
    assert tipos_de_erro(None, OURO, CARD, False) == ["json inválido"]


def test_nao_encontrados_aproximado():
    assert casar_nao_encontrados(["suco laranja"], ["suco de laranja"]) == 1
    assert casar_nao_encontrados(["refri"], ["refri", "pastel"]) == 1
    assert casar_nao_encontrados([], ["pastel"]) == 0


def test_nao_enc_sem_ouro_e_nan():
    o = ped([item("X-Burguer")])
    m = agregar([r(o, o)])
    assert math.isnan(m["nao_enc_recall"])


def test_nao_encontrado_a_mais_quebra_acerto_exato():
    o = ped([item("X-Burguer")])
    p = ped([item("X-Burguer")], ne=["pastel"])
    assert not acerto_exato(p, o)


# ------------------------------------------------------------------ guardrails
def test_guardrails_corrige_grafia_e_move_alucinado():
    p = ped([item("acai tradicional", 1, "500 ml"), item("Pizza Calabresa", 1)])
    out, erro, corr = validar_e_corrigir("Aqui está:\n" + pedido_para_json(p) + "\nObrigado", CARD)
    assert erro is None
    assert [i.produto for i in out.itens] == ["Açaí Tradicional"]
    assert out.itens[0].tamanho == "500ml"
    assert out.nao_encontrados == ["Pizza Calabresa"]
    assert len(corr) == 3


def test_guardrails_sinaliza_retentativa():
    out, erro, _ = validar_e_corrigir("não sei", CARD)
    assert out is None and "JSON" in erro
    out, erro, _ = validar_e_corrigir('{"itens": [{"produto": "X-Burguer"}], "nao_encontrados": []}', CARD)
    assert out is None and "schema" in erro
