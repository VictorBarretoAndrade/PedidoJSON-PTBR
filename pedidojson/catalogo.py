"""Catálogo de produtos usado pelo gerador sintético.

Cada categoria tem um "pool" de produtos. O gerador sorteia cardápios a partir desses pools.
Os produtos de cada categoria são divididos em treino/validação/teste (ver gerar_dados.py),
de modo que os cardápios de teste tragam produtos que o modelo nunca viu no treino.
Produtos marcados com comum=True (ex.: Batata Frita, refrigerantes) podem aparecer em qualquer split,
como acontece na vida real.

Campos:
  nome     nome canônico (é o que aparece no cardápio e no rótulo)
  g        gênero gramatical ("m"/"f") para concordância de numerais ("um"/"uma", "dois"/"duas")
  ap       apelidos específicos (além dos gerados automaticamente a partir do nome)
  gen      termos genéricos ("refri", "pizza"); se mais de um produto do cardápio tiver o termo,
           ele vira uma menção AMBÍGUA, que o rótulo manda para "nao_encontrados"
  tam      tamanhos canônicos (vazio = sem tamanho)
  ing      ingredientes que podem ser removidos ("sem cebola")
  add      adicionais ("com bacon extra")
  obs      observações por item ("bem passado")
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class P:
    nome: str
    g: str = "m"
    ap: tuple = ()
    gen: tuple = ()
    tam: tuple = ()
    ing: tuple = ()
    add: tuple = ()
    obs: tuple = ()
    comum: bool = False


def _t(s: str) -> tuple:
    return tuple(x.strip() for x in s.split("|") if x.strip()) if s else ()


def p(nome, g="m", ap="", gen="", tam="", ing="", add="", obs="", comum=False) -> P:
    return P(nome, g, _t(ap), _t(gen), _t(tam), _t(ing), _t(add), _t(obs), comum)


@dataclass
class Categoria:
    nome: str
    produtos: list
    obs_geral: tuple
    prefixos: tuple = ()          # prefixos que admitem "Prefixo de X" / "X" (ex.: "Pizza ")
    n_produtos: tuple = (8, 14)   # quantos produtos da categoria entram num cardápio
    bebidas: tuple = (2, 6)       # quantas bebidas do pool comum entram no cardápio
    extras: list = field(default_factory=list)


# ------------------------------------------------------------------ ingredientes por família
LANCHE_ING = "cebola|picles|tomate|alface|maionese|ketchup|mostarda|queijo"
LANCHE_ADD = "bacon|cheddar|ovo|queijo|hambúrguer|catupiry|cebola caramelizada|salsicha"
LANCHE_OBS = "bem passado|ao ponto|mal passado|cortado ao meio|molho à parte|bem tostado"

PIZZA_ING = "cebola|azeitona|orégano|tomate|pimentão|milho|ervilha"
PIZZA_ADD = "borda de catupiry|borda de cheddar|bacon|catupiry|azeitona|cebola|milho"
PIZZA_OBS = "bem assada|cortar em 8 pedaços|cortar em 12 pedaços|massa fina|pouco queijo"

JAP_ING = "cebolinha|cream cheese|gergelim|pepino|wasabi|gengibre|tarê|cebola"
JAP_ADD = "cream cheese|cebolinha|tarê|gergelim|kani|salmão|shoyu extra"
JAP_OBS = "molho à parte|bem crocante|hashi extra|sem shoyu|mandar shoyu light|bem gelado"

ACAI_ING = "granola|banana|leite condensado|leite em pó|morango|paçoca|mel"
ACAI_ADD = "granola|leite condensado|leite em pó|paçoca|banana|morango|nutella|confete|ovomaltine|mel|kiwi|calda de chocolate"
ACAI_OBS = "complementos separados|bem cremoso|caprichado|batido|granola por cima"

MARMITA_ING = "feijão|farofa|salada|arroz|cebola|vinagrete|batata|pimenta"
MARMITA_ADD = "ovo frito|farofa|batata frita|feijão|queijo ralado|banana frita|salada"
MARMITA_OBS = "pouco sal|feijão separado|carne bem passada|salada separada|caprichar no arroz|sem pimenta"

LANCHE_P = dict(ing=LANCHE_ING, add=LANCHE_ADD, obs=LANCHE_OBS)
PIZZA_P = dict(tam="Broto|Média|Grande", ing=PIZZA_ING, add=PIZZA_ADD, obs=PIZZA_OBS, gen="pizza", g="f")
ACAI_P = dict(tam="300ml|500ml|700ml", ing=ACAI_ING, add=ACAI_ADD, obs=ACAI_OBS, gen="açaí")
MARMITA_P = dict(tam="P|M|G", ing=MARMITA_ING, add=MARMITA_ADD, obs=MARMITA_OBS, g="f", gen="marmita|marmitex|quentinha")

# ------------------------------------------------------------------ bebidas (pool comum)
BEBIDAS = [
    p("Coca-Cola Lata", "f", ap="coca|coca lata|coca-cola|cocacola|coca cola|cocaa", gen="refri|refrigerante|lata"),
    p("Coca-Cola Zero Lata", "f", ap="coca zero|coca-cola zero|coca zero lata|zero", gen="refri|refrigerante|lata"),
    p("Coca-Cola 2L", "f", ap="coca 2l|coca de 2 litros|coca 2 litros|coca grande|coca", gen="refri|refrigerante|refri 2l"),
    p("Guaraná Antarctica Lata", ap="guaraná|guarana|guaraná lata|guarana antartica|guaraná antártica", gen="refri|refrigerante|lata"),
    p("Guaraná Antarctica 2L", ap="guaraná 2l|guarana 2 litros|guaraná de 2 litros|guaraná grande", gen="refri|refrigerante|refri 2l"),
    p("Guaraná Zero Lata", ap="guaraná zero|guarana zero|zero", gen="refri|refrigerante|lata"),
    p("Fanta Laranja Lata", "f", ap="fanta|fanta laranja|fanta lata", gen="refri|refrigerante|lata"),
    p("Fanta Uva Lata", "f", ap="fanta uva", gen="refri|refrigerante|lata"),
    p("Sprite Lata", ap="sprite|sprite lata|soda", gen="refri|refrigerante|lata"),
    p("Pepsi Lata", "f", ap="pepsi|pepsi lata", gen="refri|refrigerante|lata"),
    p("Água Mineral 500ml", "f", ap="água|agua|água mineral|agua mineral|água sem gás|agua sem gas", gen="água"),
    p("Água com Gás 500ml", "f", ap="água com gás|agua com gas|água c/ gás|água gaseificada", gen="água"),
    p("Suco Del Valle Uva", ap="del valle uva|suco de uva|suco uva|del vale uva", gen="suco|suquinho"),
    p("Suco Del Valle Pêssego", ap="del valle pêssego|suco de pêssego|suco de pessego|del vale pessego", gen="suco|suquinho"),
    p("H2OH Limão", ap="h2oh|h2o|h2oh limão|agua com limao h2oh"),
    p("Cerveja Heineken Long Neck", "f", ap="heineken|heineken long neck|heineken ln|hnk", gen="cerveja|breja|cerva|long neck"),
    p("Cerveja Brahma Lata", "f", ap="brahma|brahma lata|brahminha", gen="cerveja|breja|cerva|latinha"),
    p("Cerveja Original 600ml", "f", ap="original|original 600|original garrafa|cerveja original", gen="cerveja|breja|cerva"),
    p("Chá Mate Leão", ap="mate|matte leão|chá mate|cha mate|mate leão"),
    p("Schweppes Citrus Lata", "f", ap="schweppes|schweps|schweppes citrus|citrus", gen="refri|refrigerante|lata"),
]

# ------------------------------------------------------------------ categorias
HAMBURGUERIA = Categoria(
    "hamburgueria",
    prefixos=("Milkshake de ",),
    obs_geral=_t("sem talher|mandar sachê de ketchup|troco pra 50|troco para 100|pago no cartão|"
                 "interfone quebrado, liga quando chegar|deixar na portaria|capricha aí|"
                 "não precisa de guardanapo|mandar maionese extra|entregar no bloco B|é aniversário do meu filho"),
    produtos=[
        p("X-Burguer", ap="x burguer|xburguer|x-burger|x burger|xis burguer|x-búrguer|cheese burguer", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Salada", ap="x salada|xsalada|xis salada|x-saladinha", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Bacon", ap="x bacon|xbacon|xis bacon|x-becon", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Tudo", ap="x tudo|xtudo|xis tudo|x-tudão|x tudão", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Egg", ap="x egg|xegg|xis egg|x-ovo|x ovo", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Frango", ap="x frango|xfrango|xis frango|x-galinha", gen="lanche", **LANCHE_P),
        p("X-Calabresa", ap="x calabresa|xcalabresa|xis calabresa|x-calabreso", gen="lanche", **LANCHE_P),
        p("X-Picanha", ap="x picanha|xpicanha|xis picanha", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Egg Bacon", ap="x egg bacon|x-egg-bacon|xis egg bacon|x ovo bacon", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("X-Coração", ap="x coração|x coracao|x-coracao|xis coração", gen="lanche", **LANCHE_P),
        p("Cheeseburger Duplo", ap="cheese duplo|cheeseburger duplo|cheeseburguer duplo|duplo", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("Smash Burguer", ap="smash|smash burger|smash burguer|smesh", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("Burguer Vegano", ap="vegano|hamburguer vegano|burger vegano|lanche vegano", gen="lanche", **LANCHE_P),
        p("Burguer Costela", ap="burguer de costela|hamburguer de costela|costela burguer|burger costela", gen="lanche|hamburguer|hambúrguer|burguer", **LANCHE_P),
        p("Chicken Crispy", ap="chicken|crispy|frango crocante|chicken crispy", gen="lanche", **LANCHE_P),
        p("Hot Dog Tradicional", ap="cachorro quente|cachorro-quente|dogão|hotdog|hot dog", gen="dog", **LANCHE_P),
        p("Hot Dog Duplo", ap="dog duplo|cachorro quente duplo|hotdog duplo|dogão duplo", gen="dog", **LANCHE_P),
        p("Misto Quente", ap="misto|misto quente|mistão", ing="queijo|presunto|manteiga", add="ovo|tomate|orégano", obs="bem tostado|cortado ao meio"),
        p("Batata Frita", "f", ap="fritas|batata frita|batatinha frita|fritas", gen="batata|batatinha", tam="P|M|G", ing="sal", add="cheddar|bacon|catupiry|cheddar e bacon", obs="sem sal|bem sequinha|bem crocante", comum=True),
        p("Batata Rústica", "f", ap="batata rustica|rústica|rustica", gen="batata|batatinha", tam="P|M|G", ing="sal|alecrim", add="cheddar|bacon|parmesão", obs="bem crocante|molho à parte"),
        p("Onion Rings", "f", ap="onion|anéis de cebola|onion ring|aneis de cebola", tam="P|G", obs="molho à parte|bem crocante"),
        p("Nuggets", ap="nugget|nuguets|nugets|frango empanado", tam="6 un|10 un", obs="molho barbecue|molho à parte"),
        p("Milkshake de Chocolate", ap="shake de chocolate|milkshake chocolate|milk shake de chocolate|shake chocolate", gen="milkshake|shake", tam="300ml|500ml", add="chantilly|calda de chocolate|ovomaltine", ing="chantilly"),
        p("Milkshake de Morango", ap="shake de morango|milkshake morango|milk shake de morango", gen="milkshake|shake", tam="300ml|500ml", add="chantilly|calda de morango", ing="chantilly"),
        p("Milkshake de Ovomaltine", ap="shake de ovomaltine|milkshake ovomaltine|ovomaltine|shake ovo", gen="milkshake|shake", tam="300ml|500ml", add="chantilly|calda de chocolate", ing="chantilly"),
        p("Sundae", ap="sundae|sunday|sorvete", add="calda de chocolate|calda de morango|granulado", ing="calda"),
        p("Brownie", ap="brownie|brownie de chocolate|browne", add="sorvete|calda de chocolate", gen="sobremesa|doce"),
        p("Petit Gâteau", ap="petit gateau|petit gâteau|petit", add="sorvete|calda", gen="sobremesa|doce"),
    ],
)

PIZZARIA = Categoria(
    "pizzaria",
    prefixos=("Pizza ", "Esfiha ", "Calzone "),
    obs_geral=_t("mandar orégano à parte|sem talher|troco pra 100|troco para 200|pago em dinheiro|pago no pix|"
                 "casa de esquina, portão azul|tocar a campainha|ligar quando chegar|bem quentinha, por favor|"
                 "mandar ketchup e maionese|deixar com o porteiro"),
    produtos=[
        p("Pizza Calabresa", ap="calabresa|pizza de calabresa|calabreza|pizza calabreza", **PIZZA_P),
        p("Pizza Mussarela", ap="mussarela|muçarela|pizza de mussarela|mussarella|pizza de queijo|muzzarela", **PIZZA_P),
        p("Pizza Portuguesa", ap="portuguesa|pizza portuguesa|portugueza", **PIZZA_P),
        p("Pizza Frango com Catupiry", ap="frango com catupiry|frango catupiry|frango c/ catupiry|pizza de frango|frango", **PIZZA_P),
        p("Pizza Quatro Queijos", ap="quatro queijos|4 queijos|pizza 4 queijos|4 queijo", **PIZZA_P),
        p("Pizza Margherita", ap="margherita|marguerita|margarita|pizza marguerita", **PIZZA_P),
        p("Pizza Pepperoni", ap="pepperoni|peperoni|pizza de pepperoni|pepironi", **PIZZA_P),
        p("Pizza Napolitana", ap="napolitana|pizza napolitana|napolitano", **PIZZA_P),
        p("Pizza Bacon", ap="bacon|pizza de bacon|pizza bacon", **PIZZA_P),
        p("Pizza Lombo", ap="lombo|pizza de lombo|lombo canadense", **PIZZA_P),
        p("Pizza Atum", ap="atum|pizza de atum|pizza atum", **PIZZA_P),
        p("Pizza Baiana", ap="baiana|pizza baiana|bahiana", **PIZZA_P),
        p("Pizza Toscana", ap="toscana|pizza toscana", **PIZZA_P),
        p("Pizza Milho com Bacon", ap="milho com bacon|milho e bacon|pizza de milho", **PIZZA_P),
        p("Pizza Palmito", ap="palmito|pizza de palmito", **PIZZA_P),
        p("Pizza Strogonoff", ap="strogonoff|estrogonofe|pizza de strogonoff|strogonof", **PIZZA_P),
        p("Pizza Chocolate", ap="chocolate|pizza de chocolate|pizza doce de chocolate|brigadeiro", tam="Broto|Média", g="f", gen="pizza doce|pizza", add="morango|granulado|confete", ing="granulado", obs="bem assada"),
        p("Pizza Banana com Canela", ap="banana com canela|banana canela|pizza de banana", tam="Broto|Média", g="f", gen="pizza doce|pizza", add="sorvete|leite condensado", ing="canela"),
        p("Pizza Romeu e Julieta", ap="romeu e julieta|pizza romeu e julieta|goiabada com queijo", tam="Broto|Média", g="f", gen="pizza doce|pizza", ing="goiabada"),
        p("Esfiha de Carne", "f", ap="esfiha carne|esfirra de carne|esfiha de carne|esfira de carne", gen="esfiha|esfirra", ing="cebola|tomate", add="limão|queijo"),
        p("Esfiha de Queijo", "f", ap="esfiha queijo|esfirra de queijo|esfira de queijo", gen="esfiha|esfirra", add="orégano"),
        p("Esfiha de Calabresa", "f", ap="esfiha calabresa|esfirra de calabresa|esfira de calabresa", gen="esfiha|esfirra", ing="cebola"),
        p("Calzone de Frango", ap="calzone frango|calzone de frango", gen="calzone", ing="catupiry|milho", add="catupiry|bacon"),
        p("Calzone de Calabresa", ap="calzone calabresa|calzone de calabresa", gen="calzone", ing="cebola", add="catupiry|cheddar"),
        p("Pão de Alho", ap="pão de alho|pao de alho|pãozinho de alho", add="queijo", gen="entrada"),
        p("Batata Frita", "f", ap="fritas|batata frita|batatinha frita", gen="batata|batatinha", tam="P|M|G", ing="sal", add="cheddar|bacon|catupiry", obs="sem sal|bem sequinha", comum=True),
    ],
)

JAPONES = Categoria(
    "japones",
    prefixos=("Temaki ", "Uramaki ", "Hossomaki ", "Sashimi de ", "Niguiri de ", "Yakissoba de ", "Hot Roll "),
    obs_geral=_t("mandar hashi|sem hashi|mandar shoyu extra|mandar wasabi à parte|sem gengibre|troco pra 50|"
                 "pago no pix|apartamento 302|entregar na recepção|tocar o interfone 12|"
                 "é presente, capricha|mandar talher de plástico"),
    produtos=[
        p("Temaki Salmão", ap="temaki de salmão|temaki salmao|temaki de salmao|tmk salmão", gen="temaki", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Temaki Salmão Grelhado", ap="temaki salmão grelhado|temaki grelhado|temaki de salmão grelhado|temaki salmao grelhado", gen="temaki", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Temaki Atum", ap="temaki de atum|temaki atum", gen="temaki", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Temaki Camarão", ap="temaki de camarão|temaki camarao|temaki de camarao", gen="temaki", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Temaki Skin", ap="temaki skin|temaki de skin|temaki de pele", gen="temaki", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Temaki Filadélfia", ap="temaki filadelfia|temaki philadelphia|temaki fila", gen="temaki", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Hot Roll", ap="hot roll|hotroll|hot holl|hot", tam="8 peças|16 peças", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Hot Roll Camarão", ap="hot roll de camarão|hot roll camarao|hot de camarão", tam="8 peças|16 peças", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Hossomaki Salmão", ap="hossomaki|hossomaki de salmão|hosomaki salmão|hossomaki salmao", tam="8 peças|16 peças", ing="gergelim|cebolinha", obs=JAP_OBS),
        p("Hossomaki Pepino", ap="hossomaki de pepino|kappa maki|hossomaki pepino", tam="8 peças|16 peças", ing="gergelim", obs=JAP_OBS),
        p("Uramaki Filadélfia", ap="uramaki filadelfia|uramaki philadelphia|filadélfia|uramaki fila", tam="8 peças|16 peças", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Uramaki Califórnia", ap="uramaki california|califórnia|california|uramaki de kani", tam="8 peças|16 peças", ing=JAP_ING, add=JAP_ADD, obs=JAP_OBS),
        p("Niguiri de Salmão", ap="niguiri salmão|niguiri de salmao|nigiri de salmão|niguiri", tam="2 peças|4 peças", ing="wasabi", obs=JAP_OBS),
        p("Sashimi de Salmão", ap="sashimi salmão|sashimi de salmao|sashimi", tam="5 fatias|10 fatias", ing="wasabi|gengibre", obs=JAP_OBS),
        p("Sashimi de Atum", ap="sashimi atum|sashimi de atum", tam="5 fatias|10 fatias", ing="wasabi|gengibre", obs=JAP_OBS),
        p("Combinado 20 Peças", ap="combinado de 20|combo 20 peças|combinado 20 peças|combinado 20", gen="combinado|combo", ing="cream cheese|pepino|kani", obs="sem peças com cream cheese|só salmão|mandar shoyu extra"),
        p("Combinado 30 Peças", ap="combinado de 30|combo 30 peças|combinado 30 peças|combinado 30", gen="combinado|combo", ing="cream cheese|pepino|kani", obs="sem peças com cream cheese|só salmão|mandar shoyu extra"),
        p("Combinado 40 Peças", ap="combinado de 40|combo 40 peças|combinado 40 peças|combinado 40", gen="combinado|combo", ing="cream cheese|pepino|kani", obs="sem peças com cream cheese|só salmão"),
        p("Yakissoba de Frango", ap="yakissoba frango|yakisoba de frango|yakissoba de frango|yaki de frango", gen="yakissoba|yakisoba", tam="Individual|Família", ing="brócolis|cenoura|repolho|cebola", add="ovo|frango|legumes extra", obs="molho à parte|bem molhadinho"),
        p("Yakissoba de Carne", ap="yakissoba carne|yakisoba de carne|yakissoba de carne|yaki de carne", gen="yakissoba|yakisoba", tam="Individual|Família", ing="brócolis|cenoura|repolho|cebola", add="ovo|carne|legumes extra", obs="molho à parte|bem molhadinho"),
        p("Yakissoba Misto", ap="yakissoba misto|yakisoba misto|yaki misto", gen="yakissoba|yakisoba", tam="Individual|Família", ing="brócolis|cenoura|repolho|cebola", add="ovo|camarão", obs="molho à parte"),
        p("Guioza", ap="guioza|gyoza|guiosa|pastelzinho japonês", tam="4 un|8 un", obs="molho à parte|bem crocante"),
        p("Harumaki", ap="harumaki|rolinho primavera|harumaki de legumes|harumak", tam="2 un|4 un", obs="molho à parte"),
        p("Shimeji na Manteiga", ap="shimeji|shimeji na manteiga|shimegi", ing="cebolinha|manteiga", obs="bem passado"),
        p("Sunomono", ap="sunomono|salada de pepino|sunomomo", ing="gergelim|kani"),
        p("Missoshiru", ap="missoshiru|sopa de missô|misso|missô", ing="tofu|cebolinha"),
        p("Ceviche de Salmão", ap="ceviche|ceviche de salmão|ceviche salmao", ing="cebola roxa|pimenta|coentro", obs="pouca pimenta"),
        p("Ebi Furai", ap="ebi furai|camarão empanado|ebifurai", tam="4 un|8 un", obs="molho à parte"),
    ],
)

ACAITERIA = Categoria(
    "acai",
    prefixos=("Creme de ", "Smoothie de "),
    n_produtos=(6, 12),
    bebidas=(1, 4),
    obs_geral=_t("mandar colher|sem colher|troco pra 20|troco para 50|pago no pix|bem gelado|"
                 "entregar rápido que derrete|portão de madeira|casa 3|ligar quando chegar"),
    produtos=[
        p("Açaí Tradicional", ap="açaí|acai|açai|açaí puro|açaí tradicional|acaí", **ACAI_P),
        p("Açaí com Banana", ap="açaí com banana|acai com banana|açaí c/ banana|açaí banana", **ACAI_P),
        p("Açaí com Morango", ap="açaí com morango|acai com morango|açaí c/ morango|açaí morango", **ACAI_P),
        p("Açaí Zero", ap="açaí zero|acai zero|açaí sem açúcar|açaí diet", **ACAI_P),
        p("Açaí com Cupuaçu", ap="açaí com cupuaçu|açaí e cupuaçu|mix açaí cupuaçu|acai com cupuacu", **ACAI_P),
        p("Açaí Fit", ap="açaí fit|acai fit|açaí fitness", **ACAI_P),
        p("Açaí com Nutella", ap="açaí com nutella|acai nutella|açaí c/ nutella|açaí nutella", **ACAI_P),
        p("Cupuaçu", ap="cupuaçu|cupuacu|creme de cupuaçu|cupu", tam="300ml|500ml|700ml", ing=ACAI_ING, add=ACAI_ADD, obs=ACAI_OBS),
        p("Creme de Ninho", ap="creme de ninho|ninho|creme ninho", tam="300ml|500ml", ing=ACAI_ING, add=ACAI_ADD, obs=ACAI_OBS),
        p("Creme de Paçoca", ap="creme de paçoca|creme de pacoca|paçoca cremosa", tam="300ml|500ml", ing=ACAI_ING, add=ACAI_ADD, obs=ACAI_OBS),
        p("Barca de Açaí", "f", ap="barca|barca de açaí|barca de acai|barquinha", tam="1 pessoa|2 pessoas", ing=ACAI_ING, add=ACAI_ADD, obs=ACAI_OBS),
        p("Milkshake de Açaí", ap="milkshake de açaí|shake de açaí|milk shake de acai", gen="milkshake|shake", tam="300ml|500ml", add="leite condensado|leite em pó", ing="chantilly"),
        p("Vitamina de Açaí", "f", ap="vitamina de açaí|vitamina de acai|vitamina açaí", gen="vitamina", tam="300ml|500ml", ing="açúcar|banana", add="aveia|mel"),
        p("Smoothie de Morango", ap="smoothie de morango|smoothie morango|smoothie", tam="300ml|500ml", ing="açúcar", add="mel|hortelã"),
        p("Sorvete de Creme", ap="sorvete de creme|sorvete creme|sorvetinho de creme", gen="sorvete", tam="1 bola|2 bolas", add="calda de chocolate|granulado"),
        p("Sorvete de Chocolate", ap="sorvete de chocolate|sorvete chocolate", gen="sorvete", tam="1 bola|2 bolas", add="calda de chocolate|granulado"),
        p("Picolé de Fruta", ap="picolé|picole de fruta|picolé de fruta|picolezinho"),
        p("Copo da Felicidade", ap="copo da felicidade|copo felicidade", tam="300ml|500ml", ing="morango|brigadeiro", add="nutella|morango"),
    ],
)

MARMITARIA = Categoria(
    "marmita",
    prefixos=("Marmita ", "Executivo ", "Suco de "),
    obs_geral=_t("sem talher|mandar talher|mandar guardanapo|troco pra 50|pago na entrega|pago no pix|"
                 "entregar até meio dia|é pra empresa, falar com a recepção|sala 304|chamar no whatsapp quando chegar|"
                 "mandar pimenta à parte|nota fiscal no CNPJ"),
    produtos=[
        p("Marmita Frango Grelhado", ap="marmita de frango grelhado|marmitex de frango|frango grelhado|marmita de frango|quentinha de frango", **MARMITA_P),
        p("Marmita Bife Acebolado", ap="marmita de bife|bife acebolado|marmitex de bife|marmita bife|bife", **MARMITA_P),
        p("Marmita Feijoada", ap="marmita de feijoada|marmitex de feijoada|feijoada|feijuca", **MARMITA_P),
        p("Marmita Strogonoff de Frango", ap="strogonoff|marmita de strogonoff|estrogonofe de frango|strogonoff de frango|strogonofe", **MARMITA_P),
        p("Marmita Parmegiana", ap="parmegiana|marmita de parmegiana|parmegiana de frango|parmê|marmitex de parmegiana", **MARMITA_P),
        p("Marmita Fitness", ap="marmita fit|marmita fitness|fitness|marmitex fit|fit", **MARMITA_P),
        p("Marmita Carne de Panela", ap="carne de panela|marmita de carne de panela|marmitex de carne de panela", **MARMITA_P),
        p("Marmita Peixe Frito", ap="peixe frito|marmita de peixe|marmitex de peixe|peixe", **MARMITA_P),
        p("Marmita Lasanha à Bolonhesa", ap="lasanha|marmita de lasanha|lasanha bolonhesa|lazanha", **MARMITA_P),
        p("Marmita Costela", ap="costela|marmita de costela|costelinha|marmitex de costela", **MARMITA_P),
        p("Marmita Frango à Passarinho", ap="frango a passarinho|frango à passarinho|marmita de frango a passarinho", **MARMITA_P),
        p("Marmita Vegetariana", ap="vegetariana|marmita vegetariana|marmitex vegetariano|veggie", **MARMITA_P),
        p("Prato Feito", ap="pf|prato feito|p.f.|prato do dia", ing=MARMITA_ING, add=MARMITA_ADD, obs=MARMITA_OBS),
        p("Executivo de Frango", ap="executivo de frango|executivo frango|exec de frango", gen="executivo", ing=MARMITA_ING, add=MARMITA_ADD, obs=MARMITA_OBS),
        p("Executivo de Picanha", ap="executivo de picanha|executivo picanha|exec de picanha|picanha", gen="executivo", ing=MARMITA_ING, add=MARMITA_ADD, obs=MARMITA_OBS),
        p("Feijoada Completa", "f", ap="feijoada completa|feijuca completa", tam="Individual|Para 2", ing="couve|farofa|torresmo|laranja", add="torresmo|couve|farofa", obs="caldo separado"),
        p("Salada Caesar", "f", ap="salada caesar|caesar|salada ceasar|salada cesar", gen="salada", ing="croutons|parmesão|molho", add="frango|bacon", obs="molho à parte"),
        p("Salada Verde", "f", ap="salada verde|salada simples|saladinha", gen="salada", ing="cebola|tomate", add="ovo|frango", obs="molho à parte"),
        p("Omelete", ap="omelete|omelete simples|omelet|omeleti", ing="queijo|presunto|cebola", add="queijo|tomate|frango"),
        p("Sopa de Legumes", "f", ap="sopa|sopa de legumes|sopinha", tam="300ml|500ml", obs="bem quente"),
        p("Pudim", ap="pudim|pudim de leite|pudinzinho", gen="sobremesa|doce"),
        p("Mousse de Maracujá", ap="mousse|mousse de maracuja|mouse de maracujá", gen="sobremesa|doce"),
        p("Suco de Laranja", ap="suco de laranja|laranja|suco laranja", gen="suco|suquinho", tam="300ml|500ml", ing="açúcar|gelo", obs="sem açúcar|com pouco gelo"),
        p("Suco de Limão", ap="suco de limão|limonada|suco de limao", gen="suco|suquinho", tam="300ml|500ml", ing="açúcar|gelo", obs="sem açúcar|com pouco gelo"),
        p("Suco de Maracujá", ap="suco de maracujá|maracujá|suco de maracuja", gen="suco|suquinho", tam="300ml|500ml", ing="açúcar|gelo", obs="sem açúcar|com pouco gelo"),
    ],
)

MERCADO = Categoria(
    "farmacia_mercado",
    prefixos=(),
    bebidas=(0, 4),
    obs_geral=_t("se não tiver, pode ser similar|pode trocar por outra marca|mandar nota fiscal|pago no cartão na entrega|"
                 "troco pra 100|deixar com o porteiro|é urgente|ligar antes de sair|apartamento 54|não tocar a campainha, bebê dormindo"),
    produtos=[
        p("Dipirona 500mg", "f", ap="dipirona|dipirona 500|novalgina|dipirona 500 mg", gen="remédio pra dor|analgésico", obs="pode ser genérico|genérico"),
        p("Paracetamol 750mg", ap="paracetamol|tylenol|paracetamol 750|paracetamol 750 mg", gen="remédio pra dor|analgésico", obs="pode ser genérico|genérico"),
        p("Dorflex", ap="dorflex|dor flex|dorflex 10 comprimidos", gen="remédio pra dor|analgésico"),
        p("Ibuprofeno 400mg", ap="ibuprofeno|advil|ibuprofeno 400|alivium", gen="remédio pra dor|analgésico", obs="pode ser genérico"),
        p("Soro Fisiológico", ap="soro|soro fisiológico|soro fisiologico", tam="100ml|250ml|500ml"),
        p("Protetor Solar FPS 50", ap="protetor solar|protetor|filtro solar|protetor fps 50|protetor 50", tam="120ml|200ml"),
        p("Fralda Infantil", "f", ap="fralda|fraldas|fralda infantil|fralda de bebê|pacote de fralda", tam="P|M|G|XG", obs="marca pampers|marca huggies|qualquer marca"),
        p("Lenço Umedecido", ap="lenço umedecido|lenco umedecido|lencinho|toalhinha umedecida"),
        p("Sabonete Dove", ap="sabonete|dove|sabonete dove|sabonete em barra", obs="original|qualquer fragrância"),
        p("Pasta de Dente Colgate", "f", ap="pasta de dente|colgate|creme dental|pasta de dentes"),
        p("Escova de Dente", "f", ap="escova de dente|escova|escova de dentes", obs="cerdas macias|macia"),
        p("Shampoo Seda", ap="shampoo|xampu|shampoo seda|seda"),
        p("Desodorante Rexona", ap="desodorante|rexona|desodorante rexona|desodorante aerosol"),
        p("Álcool em Gel", ap="álcool em gel|alcool gel|álcool gel|alcool em gel", tam="70ml|500ml"),
        p("Leite Integral 1L", ap="leite|leite integral|caixa de leite|leite de caixinha", gen="leite", obs="marca italac|qualquer marca"),
        p("Leite Desnatado 1L", ap="leite desnatado|desnatado|leite magro", gen="leite"),
        p("Pão de Forma", ap="pão de forma|pao de forma|pão de forma integral|pãozinho de forma", obs="integral se tiver|bem fresquinho"),
        p("Ovos Brancos 12 un", ap="ovos|ovo|dúzia de ovos|ovos brancos|cartela de ovos", gen="ovos"),
        p("Arroz Branco 5kg", ap="arroz|arroz branco|pacote de arroz|arroz 5kg|arroz 5 quilos"),
        p("Feijão Carioca 1kg", ap="feijão|feijao|feijão carioca|feijão carioquinha"),
        p("Café Pilão 500g", ap="café|cafe|pó de café|café pilão|pilão"),
        p("Açúcar Refinado 1kg", ap="açúcar|acucar|açúcar refinado|pacote de açúcar"),
        p("Papel Higiênico 12 rolos", ap="papel higiênico|papel higienico|papel|pacote de papel higiênico"),
        p("Detergente Ypê", ap="detergente|ypê|ype|detergente ypê", obs="neutro|qualquer fragrância"),
        p("Banana Prata", "f", ap="banana|bananas|banana prata|cacho de banana", tam="1kg|2kg", obs="bem madura|não muito madura|verdinha"),
        p("Gelo 5kg", ap="gelo|saco de gelo|pacote de gelo|gelo 5kg"),
        p("Carvão 3kg", ap="carvão|carvao|saco de carvão|carvão 3kg"),
        p("Pilha AA", "f", ap="pilha|pilhas|pilha aa|pilha pequena", tam="2 un|4 un", obs="alcalina"),
    ],
)

CATEGORIAS = [HAMBURGUERIA, PIZZARIA, JAPONES, ACAITERIA, MARMITARIA, MERCADO]

# Produtos "de fora": coisas que o cliente pode pedir e que não existem no cardápio sorteado.
# O gerador ainda checa se o termo não colide com algum apelido do cardápio.
FORA_EXTRAS = _t(
    "pastel de carne|pastel de queijo|coxinha|kibe|pão de queijo|tapioca|cuscuz|acarajé|"
    "suco de abacaxi|suco de goiaba|caldo de cana|vinho tinto|whisky|energético|red bull|"
    "picanha na chapa|lasanha de berinjela|sushi doce|tempurá de sorvete|bolo de pote|brigadeiro|"
    "churros|crepe|panqueca|salgadinho|chocolate kitkat|bala halls|chiclete|cigarro|"
    "sorvete de flocos|torta de limão|bauru|beirute|wrap de frango|poke de salmão|"
    "escondidinho|moqueca|baião de dois|tapioca de frango|batata doce frita|mandioca frita|"
    "camarão na moranga|frango xadrez|rolinho de queijo|kombucha|água de coco|chopp|"
    "absorvente|termômetro|band-aid|vitamina c|repelente|cotonete|esmalte|barbeador"
)
