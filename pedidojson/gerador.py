"""Gerador sintético determinístico: cria o texto do pedido e o rótulo ao mesmo tempo.

Ideia central: o rótulo nunca é inferido a partir do texto. Primeiro sorteamos a estrutura
(produtos, quantidades, tamanhos, modificações), depois "renderizamos" essa estrutura em texto
informal. Assim o rótulo está correto por construção.
"""
from __future__ import annotations

import random
import re
import unicodedata
from difflib import SequenceMatcher
from dataclasses import dataclass

from .catalogo import BEBIDAS, CATEGORIAS, FORA_EXTRAS, P, Categoria
from .schema import Cardapio, Item, Pedido, ProdutoCardapio, normalizar

SPLITS = ("treino", "validacao", "teste")


# ===================================================================== split de produtos
def dividir_produtos(seed: int = 13) -> dict[str, dict[str, list[P]]]:
    """Divide o pool de cada categoria em treino/validação/teste (60/20/20).

    Produtos comuns (comum=True) entram em todos os splits.
    Retorna {categoria: {split: [produtos]}}.
    """
    rng = random.Random(seed)
    out = {}
    for cat in CATEGORIAS:
        comuns = [x for x in cat.produtos if x.comum]
        resto = [x for x in cat.produtos if not x.comum]
        rng.shuffle(resto)
        n = len(resto)
        n_te = max(3, round(n * 0.2))
        n_va = max(3, round(n * 0.2))
        te, va, tr = resto[:n_te], resto[n_te:n_te + n_va], resto[n_te + n_va:]
        out[cat.nome] = {"treino": comuns + tr, "validacao": comuns + va, "teste": comuns + te}
    return out


def dividir_bebidas(seed: int = 13) -> dict[str, list[P]]:
    """Bebidas são de marcas reais e repetidas em qualquer cardápio: ficam em todos os splits."""
    return {s: list(BEBIDAS) for s in SPLITS}


# ===================================================================== cardápios
@dataclass
class CardapioGerado:
    cardapio: Cardapio
    categoria: Categoria
    produtos: list[P]                       # definições completas
    apelidos: dict[str, list[str]]          # nome -> apelidos inequívocos neste cardápio
    ambiguos: dict[str, list[str]]          # termo genérico -> nomes (>=2) que ele poderia ser
    termos: set[str]                        # todos os termos normalizados (para checar "fora do cardápio")
    vizinhos: list = None                   # produtos do mesmo pool (mesmo split) que NÃO entraram no cardápio
    fora_base: list = None                  # termos de outras categorias (mesmo split) + lista extra
    cache_fora: tuple = None                # (pool_fora, negativos_dificeis), calculado sob demanda


def _sem_acento(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def apelidos_automaticos(prod: P, prefixos: tuple) -> set[str]:
    nome = prod.nome
    low = nome.lower()
    aps = {low, _sem_acento(low)}
    if "-" in low:
        aps.add(low.replace("-", " "))
        aps.add(low.replace("-", ""))
    for pre in prefixos:
        if nome.startswith(pre):
            resto = nome[len(pre):].lower()
            base = pre.strip().lower()
            if resto.startswith(("de ", "com ", "da ", "do ")):
                continue
            if base.endswith(" de"):
                aps.add(f"{base[:-3]} {resto}")
            else:
                aps.add(f"{base} de {resto}")
    return aps


def montar_cardapio(cat: Categoria, pool: list[P], bebidas: list[P], rng: random.Random, cid: str) -> CardapioGerado:
    comuns = [x for x in pool if x.comum]
    outros = [x for x in pool if not x.comum]
    k = min(len(outros), rng.randint(*cat.n_produtos))
    escolhidos = rng.sample(outros, k)
    # produtos comuns entram com 70% de chance
    escolhidos += [c for c in comuns if rng.random() < 0.7]
    kb = min(len(bebidas), rng.randint(*cat.bebidas))
    escolhidos += rng.sample(bebidas, kb)
    # ordem do cardápio: comida (embaralhada) e depois bebidas, como nos apps
    produtos = escolhidos

    termo2nomes: dict[str, set[str]] = {}
    genericos: set[str] = set()
    for prod in produtos:
        termos = apelidos_automaticos(prod, cat.prefixos) | {a.lower() for a in prod.ap}
        for g in prod.gen:
            genericos.add(g.lower())
            termos.add(g.lower())
        for t in termos:
            termo2nomes.setdefault(normalizar(t), set()).add(prod.nome)

    apelidos: dict[str, list[str]] = {}
    for prod in produtos:
        cand = apelidos_automaticos(prod, cat.prefixos) | {a.lower() for a in prod.ap} | {g.lower() for g in prod.gen}
        ok = sorted(c for c in cand if termo2nomes[normalizar(c)] == {prod.nome})
        apelidos[prod.nome] = ok or [prod.nome.lower()]
    ambiguos = {
        g: sorted(termo2nomes[normalizar(g)])
        for g in sorted(genericos)
        if len(termo2nomes[normalizar(g)]) >= 2
    }
    cardapio = Cardapio(
        id=cid,
        produtos=[ProdutoCardapio(nome=x.nome, tamanhos=list(x.tam)) for x in produtos],
    )
    nomes_escolhidos = {x.nome for x in produtos}
    vizinhos = [x for x in list(pool) + list(bebidas) if x.nome not in nomes_escolhidos]
    return CardapioGerado(cardapio, cat, produtos, apelidos, ambiguos, set(termo2nomes), vizinhos)


def gerar_cardapios(split: str, n: int, seed: int) -> list[CardapioGerado]:
    rng = random.Random(f"cardapios-{split}-{seed}")
    prods = dividir_produtos()
    bebs = dividir_bebidas()[split]
    out = []
    for i in range(n):
        cat = CATEGORIAS[i % len(CATEGORIAS)]
        cg = montar_cardapio(cat, prods[cat.nome][split], bebs, rng, f"{split[:2]}-{cat.nome}-{i:03d}")
        # termos de outras categorias vêm só do MESMO split, para não vazar nomes de produtos de teste no treino
        outros = {x.nome.lower() for c in CATEGORIAS if c.nome != cat.nome for x in prods[c.nome][split] if not x.comum}
        cg.fora_base = sorted(set(FORA_EXTRAS) | outros)
        out.append(cg)
    return out


# ===================================================================== renderização
NUM_M = {1: "um", 2: "dois", 3: "três", 4: "quatro", 5: "cinco", 6: "seis", 7: "sete", 8: "oito", 10: "dez", 12: "doze"}
NUM_F = {**NUM_M, 1: "uma", 2: "duas"}

TAM_VARIANTES = {
    "P": {"m": ["pequeno", "P", "peq", "tamanho P", "pequenininho"], "f": ["pequena", "P", "peq", "tamanho P", "pequenininha"]},
    "M": {"m": ["médio", "medio", "M", "tamanho M", "média"], "f": ["média", "media", "M", "tamanho M"]},
    "G": {"m": ["grande", "G", "gde", "tamanho G", "grandão"], "f": ["grande", "G", "gde", "tamanho G", "grandona"]},
    "XG": {"m": ["XG", "extra grande", "tamanho XG"], "f": ["XG", "extra grande", "tamanho XG"]},
    "Broto": {"f": ["broto", "pequena", "brotinho", "tamanho broto"]},
    "Média": {"f": ["média", "media", "M", "tamanho média"]},
    "Grande": {"f": ["grande", "G", "gigante", "tamanho grande", "grandona"]},
    "Individual": {"m": ["individual", "pequeno", "pra uma pessoa"]},
    "Família": {"m": ["família", "familia", "grande", "tamanho família"]},
    "Para 2": {"f": ["pra 2", "para duas pessoas", "pra dois"]},
}


def variantes_tamanho(t: str, g: str) -> list[str]:
    if t in TAM_VARIANTES:
        d = TAM_VARIANTES[t]
        return d.get(g) or next(iter(d.values()))
    m = re.match(r"^(\d+(?:,\d+)?)\s*(ml|un|peças|fatias|pessoas?|bolas?|kg|g|L)$", t)
    if m:
        n, u = m.groups()
        if u == "ml":
            v = [f"{n}ml", f"{n} ml", f"de {n}", f"{n}"]
            if n == "500":
                v.append("de meio litro")
            return v
        if u == "un":
            return [f"de {n}", f"com {n}", f"{n} unidades", f"de {n} unidades"]
        if u == "peças":
            return [f"de {n}", f"com {n} peças", f"{n} peças", f"{n} pç"]
        if u == "fatias":
            return [f"de {n} fatias", f"com {n} fatias", f"{n} fatias"]
        if u.startswith("pessoa"):
            return [f"pra {n}", f"para {n} pessoa{'s' if n != '1' else ''}", f"de {n}"]
        if u.startswith("bola"):
            return [f"de {n} bola{'s' if n != '1' else ''}", f"com {n} bola{'s' if n != '1' else ''}"]
        if u == "kg":
            return [f"{n}kg", f"{n} kg", f"{n} quilo{'s' if n != '1' else ''}"]
    return [t, t.lower()]


ABERTURAS = [
    "", "", "", "oi, ", "oi! ", "boa noite, ", "boa tarde! ", "bom dia, ", "olá, tudo bem? ", "opa, ", "e aí, ",
    "quero ", "queria ", "vou querer ", "manda ", "me vê ", "me ve ", "gostaria de pedir ", "pode mandar ",
    "boa noite, queria ", "oi, quero ", "por favor, ", "qro ", "me manda ", "pfv ", "eu quero ", "seria ",
]
FECHOS = [
    "", "", "", "", " obrigado", " obrigada", " valeu", " vlw", " pfv", " por favor", " obg", ", valeu!", ". brigado",
    " é isso", ", só isso", ". só isso mesmo", " tmj", "!!", "!",
]
EMOJIS = ["🍔", "🍕", "🙏", "😋", "🤤", "❤️", "😁", "👍", "🔥", "🥤", "🍣", "😅"]


def _quantidade_txt(q: int, g: str, rng: random.Random) -> tuple[str, bool]:
    """Retorna (texto, é_prefixo). Pode ser vazio para q=1."""
    if q == 1:
        return rng.choice([NUM_F[1] if g == "f" else NUM_M[1], "1", "1", "", "", "1x"]), True
    if q == 6 and rng.random() < 0.4:
        return "meia dúzia de", True
    if q == 12 and rng.random() < 0.5:
        return "uma dúzia de", True
    r = rng.random()
    if r < 0.45 and q in NUM_M:
        return (NUM_F if g == "f" else NUM_M)[q], True
    if r < 0.85:
        return str(q), True
    return f"{q}x", True


def _typo(palavra: str, rng: random.Random) -> str:
    if len(palavra) < 5:
        return palavra
    i = rng.randrange(1, len(palavra) - 1)
    op = rng.choice(["troca", "apaga", "dobra", "acento"])
    if op == "troca" and palavra[i].isalpha() and palavra[i + 1].isalpha():
        return palavra[:i] + palavra[i + 1] + palavra[i] + palavra[i + 2:]
    if op == "apaga" and palavra[i].isalpha():
        return palavra[:i] + palavra[i + 1:]
    if op == "dobra" and palavra[i].isalpha():
        return palavra[:i] + palavra[i] + palavra[i:]
    return _sem_acento(palavra)


def _com_typo(texto: str, cg: CardapioGerado, rng: random.Random) -> str:
    """Aplica um erro de digitação, desde que o resultado não vire apelido de outro produto."""
    palavras = texto.split(" ")
    idx = [i for i, w in enumerate(palavras) if len(w) >= 5]
    if not idx:
        return texto
    i = rng.choice(idx)
    palavras[i] = _typo(palavras[i], rng)
    novo = " ".join(palavras)
    if normalizar(novo) in cg.termos and normalizar(novo) != normalizar(texto):
        return texto
    return novo


def _juntar(lista: list[str], rng: random.Random) -> str:
    if len(lista) == 1:
        return lista[0]
    estilo = rng.random()
    if estilo < 0.6:
        return ", ".join(lista[:-1]) + rng.choice([" e ", ", ", " e mais "]) + lista[-1]
    if estilo < 0.75:
        return "\n".join(lista)
    if estilo < 0.85:
        return " + ".join(lista)
    if estilo < 0.93:
        return "; ".join(lista)
    return " e ".join(lista)


@dataclass
class ItemPlano:
    prod: P
    qtd: int
    tamanho: str | None
    tamanho_dito: bool       # o cliente disse o tamanho?
    adicionar: list[str]
    remover: list[str]
    observacao: str | None
    obs_parcial: bool        # observação do tipo "um deles sem X"


def _sortear_qtd(rng: random.Random) -> int:
    return rng.choices([1, 2, 3, 4, 5, 6, 10, 12], weights=[55, 22, 9, 5, 3, 3, 1.5, 1.5])[0]


def planejar_item(prod: P, rng: random.Random) -> ItemPlano:
    qtd = _sortear_qtd(rng)
    if qtd >= 6 and not (prod.gen and any(g in ("esfiha", "esfirra", "ovos") for g in prod.gen)) and rng.random() < 0.7:
        qtd = rng.choice([1, 2, 3])
    tamanho, dito = None, False
    if prod.tam:
        if rng.random() < 0.78:
            tamanho, dito = rng.choice(prod.tam), True
    remover = []
    if prod.ing and rng.random() < 0.28:
        remover = rng.sample(prod.ing, rng.choice([1, 1, 1, 2]) if len(prod.ing) > 1 else 1)
    adicionar = []
    if prod.add and rng.random() < 0.2:
        cands = [a for a in prod.add if a not in remover]
        if cands:
            adicionar = rng.sample(cands, 1 if len(cands) == 1 or rng.random() < 0.8 else 2)
    obs, parcial = None, False
    if qtd >= 2 and prod.ing and rng.random() < 0.1:
        ing = rng.choice([i for i in prod.ing if i not in remover] or prod.ing)
        obs = rng.choice([f"um deles sem {ing}", f"um sem {ing}", f"só um sem {ing}", f"o do meu filho sem {ing}",
                          f"uma delas sem {ing}" if prod.g == "f" else f"um deles sem {ing}"])
        parcial = True
    elif prod.obs and rng.random() < 0.15:
        obs = rng.choice(prod.obs)
    return ItemPlano(prod, qtd, tamanho, dito, adicionar, remover, obs, parcial)


def _render_mods(it: ItemPlano, rng: random.Random) -> str:
    partes = []
    if it.remover:
        estilo = rng.random()
        if len(it.remover) == 1:
            r = it.remover[0]
            partes.append(rng.choice([f"sem {r}", f"sem {r}", f"s/ {r}", f"tira {'a' if r.endswith('a') else 'o'} {r}", f"sem {r} por favor"]))
        elif estilo < 0.5:
            partes.append(f"sem {it.remover[0]} e sem {it.remover[1]}")
        else:
            partes.append(f"sem {it.remover[0]} e {it.remover[1]}")
    if it.adicionar:
        if len(it.adicionar) == 1:
            a = it.adicionar[0]
            partes.append(rng.choice([f"com {a} extra", f"com adicional de {a}", f"+ {a}", f"add {a}", f"adiciona {a}", f"c/ {a} extra", f"com extra de {a}"]))
        else:
            a, b = it.adicionar
            partes.append(rng.choice([f"com {a} e {b} extra", f"com adicional de {a} e {b}", f"+ {a} + {b}"]))
    rng.shuffle(partes)
    return " ".join(partes)


def render_item(it: ItemPlano, cg: CardapioGerado, rng: random.Random, typos: bool) -> str:
    apelido = rng.choice(cg.apelidos[it.prod.nome])
    if rng.random() < 0.12:
        apelido = it.prod.nome  # às vezes o cliente copia o nome do cardápio
    if typos and rng.random() < 0.18:
        apelido = _com_typo(apelido, cg, rng)
    qtxt, _ = _quantidade_txt(it.qtd, it.prod.g, rng)
    tam = ""
    if it.tamanho_dito:
        tam = rng.choice(variantes_tamanho(it.tamanho, it.prod.g))
    mods = _render_mods(it, rng)
    # estrutura: [qtd] apelido [tamanho] [mods] [obs]  (com algumas permutações)
    corpo = apelido
    if tam:
        corpo = rng.choice([f"{apelido} {tam}", f"{apelido} {tam}", f"{apelido} ({tam})"])
    if qtxt and rng.random() < 0.08 and not qtxt.endswith(" de"):
        frase = f"{corpo} x{it.qtd}" if it.qtd > 1 else f"{qtxt} {corpo}"
    else:
        frase = f"{qtxt} {corpo}".strip()
    if mods:
        frase = f"{frase} {mods}"
    if it.observacao:
        frase = rng.choice([f"{frase}, {it.observacao}", f"{frase} ({it.observacao})", f"{frase} {it.observacao}"])
    return frase


def render_fora(termo: str, rng: random.Random) -> str:
    q = rng.choice(["", "", "um", "uma", "1", "2"])
    return f"{q} {termo}".strip()


def gerar_exemplo(cg: CardapioGerado, rng: random.Random, eid: str) -> dict:
    """Gera um par (pedido em texto, rótulo) para um cardápio."""
    nomes = [x for x in cg.produtos]
    n_itens = rng.choices([1, 2, 3, 4, 5], weights=[25, 30, 25, 12, 8])[0]
    n_itens = min(n_itens, len(nomes))
    prods = rng.sample(nomes, n_itens)
    planos = [planejar_item(x, rng) for x in prods]

    # caso "um X sem cebola e outro normal": mesmo produto duas vezes com mods diferentes
    duplicado = None
    if rng.random() < 0.04:
        cands = [pl for pl in planos if pl.prod.ing and pl.qtd == 1]
        if cands:
            base = cands[0]
            base.remover = [rng.choice(base.prod.ing)]
            base.adicionar, base.observacao, base.obs_parcial = [], None, False
            duplicado = ItemPlano(base.prod, 1, base.tamanho, base.tamanho_dito, [], [], None, False)

    typos = rng.random() < 0.35
    partes: list[tuple[str, object]] = [(render_item(pl, cg, rng, typos), pl) for pl in planos]
    if duplicado is not None:
        i = next(i for i, (_, pl) in enumerate(partes) if pl.prod.nome == duplicado.prod.nome)
        outro = rng.choice(["e outro normal", "e outro sem nada", "e mais um normal", "e outro completo"])
        if duplicado.prod.g == "f":
            outro = outro.replace("outro", "outra").replace("mais um", "mais uma")
        if duplicado.tamanho_dito:
            outro += f" ({rng.choice(variantes_tamanho(duplicado.tamanho, duplicado.prod.g))})"
        partes.insert(i + 1, (outro, duplicado))

    # itens fora do cardápio
    nao_enc: list[str] = []
    nao_enc_planejados: set[str] = set()
    if rng.random() < P_FORA:
        for _ in range(1 if rng.random() < 0.85 else 2):
            dificeis = _negativos_dificeis(cg)
            if dificeis and rng.random() < 0.5:
                termo = rng.choice(dificeis)
            else:
                termo = rng.choice(_pool_fora(cg))
            if termo in nao_enc_planejados:
                continue
            nao_enc_planejados.add(termo)
            partes.insert(rng.randint(0, len(partes)), (render_fora(termo, rng), ("fora", termo)))
    # menção ambígua (termo genérico que serve para 2+ produtos)
    if cg.ambiguos and rng.random() < P_AMBIGUO:
        termo = rng.choice(sorted(cg.ambiguos))
        partes.insert(rng.randint(0, len(partes)), (render_fora(termo, rng), ("fora", termo)))

    textos = [t for t, _ in partes]
    corpo = _juntar(textos, rng)

    obs_geral = None
    if rng.random() < 0.18:
        obs_geral = rng.choice(cg.categoria.obs_geral)

    abertura = rng.choice(ABERTURAS)
    fecho = rng.choice(FECHOS)
    if obs_geral:
        sep = rng.choice([". ", ". ", "\n", " - ", ", "])
        if rng.random() < 0.8:
            texto = f"{abertura}{corpo}{sep}{obs_geral}{fecho}"
        else:
            texto = f"{abertura}{obs_geral}{sep}{corpo}{fecho}"
    else:
        texto = f"{abertura}{corpo}{fecho}"

    r = rng.random()
    if r < 0.45:
        texto = texto.lower()
    elif r < 0.5:
        texto = texto.upper()
    elif texto:
        texto = texto[0].upper() + texto[1:]
    if rng.random() < 0.15:
        texto = f"{texto} {''.join(rng.sample(EMOJIS, rng.choice([1, 1, 2])))}"

    # rótulo, na ordem em que os itens aparecem no texto
    itens = []
    for _, ref in partes:
        if isinstance(ref, tuple):
            nao_enc.append(ref[1])
            continue
        pl: ItemPlano = ref
        itens.append(Item(
            produto=pl.prod.nome,
            quantidade=pl.qtd,
            tamanho=pl.tamanho if pl.tamanho_dito else None,
            adicionar=list(pl.adicionar),
            remover=list(pl.remover),
            observacao=pl.observacao,
        ))
    rotulo = Pedido(itens=itens, nao_encontrados=nao_enc, observacao_geral=obs_geral)

    meta = {
        "categoria": cg.categoria.nome,
        "n_itens": len(itens),
        "tem_fora": any(isinstance(r, tuple) and r[1] not in cg.ambiguos for _, r in partes),
        "tem_ambiguo": any(isinstance(r, tuple) and r[1] in cg.ambiguos for _, r in partes),
        "tem_tamanho_omitido": any(p.prod.tam and not p.tamanho_dito for p in planos),
        "tem_typo": typos,
    }
    return {"id": eid, "cardapio_id": cg.cardapio.id, "pedido": texto, "rotulo": rotulo.model_dump(), "meta": meta}


P_FORA = 0.25      # chance de o pedido ter item fora do cardápio
P_AMBIGUO = 0.12   # chance de ter um termo genérico ambíguo


def _vago_demais(cand: str, cg: CardapioGerado) -> bool:
    """True se o termo é igual ou está contido (palavra a palavra) em algum termo do cardápio.
    Ex.: "coca" quando o cardápio tem "coca zero" — aí não dá para afirmar que está fora."""
    n = normalizar(cand)
    c = f" {n} "
    sem_sep = n.replace("-", "").replace(" ", "")
    for t in cg.termos:
        if c in f" {t} " or t.replace("-", "").replace(" ", "") == sem_sep:
            return True
        if SequenceMatcher(None, n, t).ratio() >= 0.85:  # variação de grafia de algo que está no cardápio
            return True
    return False


def _pool_fora(cg: CardapioGerado) -> list[str]:
    """Termos fora do cardápio: produtos de outras categorias (mesmo split) + lista extra."""
    return _candidatos(cg)[0]


def _candidatos(cg: CardapioGerado) -> tuple[list[str], list[str]]:
    if cg.cache_fora is None:
        pool = [t for t in cg.fora_base if not _vago_demais(t, cg)]
        dificeis = set()
        for x in cg.vizinhos:
            for a in (x.nome.lower(), *x.ap):
                if len(a) >= 5 and not _vago_demais(a, cg):
                    dificeis.add(a)
        cg.cache_fora = (pool, sorted(dificeis))
    return cg.cache_fora


def _negativos_dificeis(cg: CardapioGerado) -> list[str]:
    """Produtos parecidos que NÃO estão neste cardápio: outros produtos da mesma categoria e bebidas
    não sorteadas (ex.: pedir "fanta uva" num cardápio sem Fanta Uva). É o caso em que o modelo tende a
    trocar por um produto parecido em vez de declarar `nao_encontrados`."""
    return _candidatos(cg)[1]


def gerar_split(split: str, n_exemplos: int, n_cardapios: int, seed: int) -> tuple[list[dict], list[dict]]:
    cards = gerar_cardapios(split, n_cardapios, seed)
    rng = random.Random(f"exemplos-{split}-{seed}")
    exemplos = []
    for i in range(n_exemplos):
        cg = cards[i % len(cards)]
        exemplos.append(gerar_exemplo(cg, rng, f"{split}-{i:05d}"))
    return exemplos, [c.cardapio.model_dump() for c in cards]
