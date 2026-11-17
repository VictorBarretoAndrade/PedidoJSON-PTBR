import random

from pedidojson.catalogo import CATEGORIAS
from pedidojson.gerador import dividir_produtos, gerar_cardapios, gerar_exemplo, gerar_split
from pedidojson.schema import Cardapio, Pedido, erros_contra_cardapio


def test_deterministico():
    a, _ = gerar_split("treino", 50, 10, seed=42)
    b, _ = gerar_split("treino", 50, 10, seed=42)
    assert a == b
    c, _ = gerar_split("treino", 50, 10, seed=7)
    assert a != c


def test_rotulos_validos_contra_o_cardapio():
    for split in ("treino", "validacao", "teste"):
        exs, cards = gerar_split(split, 300, 30, seed=42)
        por_id = {c["id"]: Cardapio.model_validate(c) for c in cards}
        for ex in exs:
            p = Pedido.model_validate(ex["rotulo"])
            assert erros_contra_cardapio(p, por_id[ex["cardapio_id"]]) == []


def test_split_de_produtos_disjunto_exceto_comuns():
    d = dividir_produtos()
    for cat in CATEGORIAS:
        tr = {p.nome for p in d[cat.nome]["treino"] if not p.comum}
        te = {p.nome for p in d[cat.nome]["teste"] if not p.comum}
        va = {p.nome for p in d[cat.nome]["validacao"] if not p.comum}
        assert not tr & te and not tr & va and not va & te
        assert len(te) >= 3


def test_apelidos_inequivocos_no_cardapio():
    for cg in gerar_cardapios("treino", 30, seed=42):
        donos = {}
        for nome, aps in cg.apelidos.items():
            for a in aps:
                assert a not in donos or donos[a] == nome, (a, nome, donos.get(a))
                donos[a] = nome
        for termo, nomes in cg.ambiguos.items():
            assert len(nomes) >= 2
            assert all(termo not in cg.apelidos[n] for n in nomes)


def test_ambiguos_e_fora_vao_para_nao_encontrados():
    cards = gerar_cardapios("treino", 30, seed=1)
    rng = random.Random(0)
    vistos_amb = vistos_fora = 0
    for i in range(1500):
        cg = cards[i % len(cards)]
        ex = gerar_exemplo(cg, rng, str(i))
        nomes = set(cg.cardapio.nomes())
        assert all(it["produto"] in nomes for it in ex["rotulo"]["itens"])
        for t in ex["rotulo"]["nao_encontrados"]:
            assert t not in nomes
            if t in cg.ambiguos:
                vistos_amb += 1
            else:
                vistos_fora += 1
        assert len(ex["rotulo"]["nao_encontrados"]) == 0 or ex["meta"]["tem_fora"] or ex["meta"]["tem_ambiguo"]
    assert vistos_amb > 20 and vistos_fora > 100


def test_quantidade_por_extenso_vira_inteiro():
    cards = gerar_cardapios("treino", 12, seed=3)
    rng = random.Random(5)
    achou = False
    for i in range(3000):
        ex = gerar_exemplo(cards[i % len(cards)], rng, str(i))
        if "meia dúzia" in ex["pedido"].lower():
            assert any(it["quantidade"] == 6 for it in ex["rotulo"]["itens"])
            achou = True
    assert achou
