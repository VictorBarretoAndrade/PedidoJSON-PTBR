# Erros reais — (d) fine-tunado + guardrails

Conjunto: Teste sintético (cardápios não vistos no treino). 57 de 100 pedidos não tiveram acerto exato; abaixo, 15 deles, escolhidos de forma determinística (rodízio entre os tipos de erro, na ordem do arquivo). Gerado automaticamente por `avaliar.py`.

Contagem de tipos entre TODOS os erros deste conjunto:

- nao_encontrados (fora do cardápio / ambíguo): 26
- item a mais / produto errado: 22
- item faltando: 20
- modificação (adicionar/remover): 16
- tamanho: 16
- quantidade: 10

## item a mais / produto errado

### `teste-00000` — tipos: item a mais / produto errado, nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Batata Rústica; Brownie; Cheeseburger Duplo; X-Salada; Burguer Vegano; Batata Frita; Água com Gás 500ml; Suco Del Valle Pêssego; Cerveja Brahma Lata; Pepsi Lata; Cerveja Original 600ml

Pedido: `me vê um hamburguer, um x-saladinha e 1 brownie adiciona calda de chocolate. pago no cartão por favor`

- Esperado: `{"itens":[{"produto":"X-Salada","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Brownie","quantidade":1,"tamanho":null,"adicionar":["calda de chocolate"],"remover":[],"observacao":null}],"nao_encontrados":["hamburguer"],"observacao_geral":"pago no cartão"}`
- Previsto: `{"itens":[{"produto":"Burguer Vegano","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"X-Salada","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Brownie","quantidade":1,"tamanho":null,"adicionar":["calda de chocolate"],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `teste-00020` — tipos: item a mais / produto errado, item faltando, nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Temaki Salmão; Sunomono; Temaki Salmão Grelhado; Yakissoba de Carne; Sashimi de Salmão; Temaki Skin; Schweppes Citrus Lata; Cerveja Heineken Long Neck; Chá Mate Leão; Água Mineral 500ml

Pedido: `Qro salada de pepino, 1 sashimi salmão de 5 fatias, 2 yakissoba carne familia e mais 2 temaki, só isso 😅`

- Esperado: `{"itens":[{"produto":"Sunomono","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Sashimi de Salmão","quantidade":1,"tamanho":"5 fatias","adicionar":[],"remover":[],"observacao":null},{"produto":"Yakissoba de Carne","quantidade":2,"tamanho":"Família","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["temaki"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Sashimi de Salmão","quantidade":1,"tamanho":"5 fatias","adicionar":[],"remover":[],"observacao":null},{"produto":"Temaki Salmão","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["Qro salada de pepino"],"observacao_geral":"só isso"}`

### `teste-00021` — tipos: item a mais / produto errado, modificação (adicionar/remover), nao_encontrados (fora do cardápio / ambíguo), tamanho

Cardápio: Copo da Felicidade; Creme de Ninho; Açaí com Nutella; Barca de Açaí; Coca-Cola Zero Lata; Suco Del Valle Uva; Cerveja Brahma Lata; Guaraná Antarctica 2L

Pedido: `2 Açaí com Nutellla s/ paçoca + banana + calda de chocolate e 2 refrigerante!!`

- Esperado: `{"itens":[{"produto":"Açaí com Nutella","quantidade":2,"tamanho":null,"adicionar":["banana","calda de chocolate"],"remover":["paçoca"],"observacao":null}],"nao_encontrados":["refrigerante"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Açaí com Nutella","quantidade":2,"tamanho":"700ml","adicionar":[],"remover":[],"observacao":null},{"produto":"Coca-Cola Zero Lata","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

## item faltando

### `teste-00012` — tipos: item faltando, modificação (adicionar/remover), quantidade, tamanho

Cardápio: Burguer Vegano; Brownie; X-Salada; Cheeseburger Duplo; Batata Rústica; Batata Frita; Schweppes Citrus Lata; Água Mineral 500ml; Coca-Cola Zero Lata

Pedido: `qro uma batata g sem sal, bem crocante; 1 citrus; água; um cheeseburguer duplo sem maionese e tomate; 4 rustica tamanho m c/ cheddar extra obg`

- Esperado: `{"itens":[{"produto":"Batata Frita","quantidade":1,"tamanho":"G","adicionar":[],"remover":["sal"],"observacao":"bem crocante"},{"produto":"Schweppes Citrus Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Água Mineral 500ml","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Cheeseburger Duplo","quantidade":1,"tamanho":null,"adicionar":[],"remover":["maionese","tomate"],"observacao":null},{"produto":"Batata Rústica","quantidade":4,"tamanho":"M","adicionar":["cheddar"],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Batata Rústica","quantidade":1,"tamanho":"G","adicionar":[],"remover":[],"observacao":"sem sal, bem crocante"},{"produto":"Schweppes Citrus Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Água Mineral 500ml","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Cheeseburger Duplo","quantidade":1,"tamanho":null,"adicionar":[],"remover":["maionese","tomate"],"observacao":null},{"produto":"Batata Rústica","quantidade":4,"tamanho":"M","adicionar":["cheddar"],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `teste-00013` — tipos: item faltando

Cardápio: Pizza Lombo; Pizza Banana com Canela; Pão de Alho; Pizza Toscana; Pizza Calabresa; Guaraná Antarctica Lata; Água com Gás 500ml; Coca-Cola 2L

Pedido: `boa tarde! lombo canadense (gigante) x2, 3 água com gás, 1x coca grande e mais uma pizza de toscana broto com milho extra!`

- Esperado: `{"itens":[{"produto":"Pizza Lombo","quantidade":2,"tamanho":"Grande","adicionar":[],"remover":[],"observacao":null},{"produto":"Água com Gás 500ml","quantidade":3,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Coca-Cola 2L","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Toscana","quantidade":1,"tamanho":"Broto","adicionar":["milho"],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Lombo","quantidade":2,"tamanho":"Grande","adicionar":[],"remover":[],"observacao":null},{"produto":"Água com Gás 500ml","quantidade":3,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Toscana","quantidade":1,"tamanho":"Broto","adicionar":["milho"],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `teste-00019` — tipos: item faltando, nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Pão de Alho; Pizza Banana com Canela; Pizza Lombo; Pizza Toscana; Pizza Calabresa; Batata Frita; Coca-Cola 2L; Água com Gás 500ml; Sprite Lata; Guaraná Antarctica 2L

Pedido: `Boa tarde! salada verde, uma coca, entrada, calabresa G x3 sem ervilha e orégano um deles sem tomate, três Água com Gás 500ml e mais 1x lata. só isso mesmo`

- Esperado: `{"itens":[{"produto":"Coca-Cola 2L","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pão de Alho","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Calabresa","quantidade":3,"tamanho":"Grande","adicionar":[],"remover":["ervilha","orégano"],"observacao":"um deles sem tomate"},{"produto":"Água com Gás 500ml","quantidade":3,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Sprite Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["salada verde"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Coca-Cola 2L","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Calabresa","quantidade":3,"tamanho":"Grande","adicionar":[],"remover":["ervilha","orégano"],"observacao":null},{"produto":"Água com Gás 500ml","quantidade":3,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["salada verde","entrada"],"observacao_geral":null}`

## modificação (adicionar/remover)

### `teste-00002` — tipos: modificação (adicionar/remover)

Cardápio: Temaki Skin; Sunomono; Yakissoba de Carne; Temaki Salmão; Temaki Salmão Grelhado; Sashimi de Salmão; Guaraná Antarctica 2L; Cerveja Original 600ml

Pedido: `Me vê 2 temaki salmao (hashi extra), 1 original e um temaki`

- Esperado: `{"itens":[{"produto":"Temaki Salmão","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":"hashi extra"},{"produto":"Cerveja Original 600ml","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["temaki"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Temaki Salmão","quantidade":2,"tamanho":null,"adicionar":["hashi"],"remover":[],"observacao":null},{"produto":"Cerveja Original 600ml","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["temaki"],"observacao_geral":null}`

### `teste-00003` — tipos: modificação (adicionar/remover), nao_encontrados (fora do cardápio / ambíguo), quantidade, tamanho

Cardápio: Creme de Ninho; Barca de Açaí; Açaí com Nutella; Copo da Felicidade; Guaraná Antarctica Lata; Suco Del Valle Pêssego; Fanta Laranja Lata; Guaraná Zero Lata

Pedido: `Boa noite, queria 1 açaí (500) sem mel, e outro completo (de 500) e 1 copo da felicidade 500 ml 👍`

- Esperado: `{"itens":[{"produto":"Açaí com Nutella","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":["mel"],"observacao":null},{"produto":"Açaí com Nutella","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":[],"observacao":null},{"produto":"Copo da Felicidade","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Açaí com Nutella","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":[],"observacao":null},{"produto":"Copo da Felicidade","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["açaí"],"observacao_geral":null}`

### `teste-00010` — tipos: modificação (adicionar/remover), quantidade, tamanho

Cardápio: Mousse de Maracujá; Executivo de Frango; Suco de Limão; Marmita Strogonoff de Frango; Marmita Lasanha à Bolonhesa; Schweppes Citrus Lata; Cerveja Original 600ml; Guaraná Antarctica Lata

Pedido: `olá, tudo bem? uma estrogonofe de frango, carne bem passada e executivo add queijo ralado obrigada`

- Esperado: `{"itens":[{"produto":"Marmita Strogonoff de Frango","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":"carne bem passada"},{"produto":"Executivo de Frango","quantidade":1,"tamanho":null,"adicionar":["queijo ralado"],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Marmita Strogonoff de Frango","quantidade":1,"tamanho":"G","adicionar":["jaleco"],"remover":[],"observacao":"carne bem passada"},{"produto":"Executivo de Frango","quantidade":1,"tamanho":null,"adicionar":["jaleco"],"remover":[],"observacao":"jaleco"},{"produto":"Marmita Strogonoff de Frango","quantidade":1,"tamanho":"G","adicionar":["jaleco"],"remover":[],"observacao":"carne bem passada"}],"nao_encontrados":[],"observacao_geral":null}`

## nao_encontrados (fora do cardápio / ambíguo)

### `teste-00009` — tipos: nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Barca de Açaí; Creme de Ninho; Copo da Felicidade; Açaí com Nutella; Coca-Cola Lata; Schweppes Citrus Lata; Cerveja Original 600ml; Guaraná Antarctica Lata

Pedido: `oi, quero dois guaraná lata, quatro creme de ninho (300), uma hossomaki pepino, cinco cerveja original 600ml e wrap de frango pfv`

- Esperado: `{"itens":[{"produto":"Guaraná Antarctica Lata","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Creme de Ninho","quantidade":4,"tamanho":"300ml","adicionar":[],"remover":[],"observacao":null},{"produto":"Cerveja Original 600ml","quantidade":5,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["hossomaki pepino","wrap de frango"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Cerveja Original 600ml","quantidade":5,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Guaraná Antarctica Lata","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Creme de Ninho","quantidade":4,"tamanho":"300ml","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["Hossomaki Pepino"],"observacao_geral":null}`

### `teste-00014` — tipos: nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Sunomono; Temaki Skin; Temaki Salmão Grelhado; Temaki Salmão; Sashimi de Salmão; Yakissoba de Carne; Coca-Cola Lata; Suco Del Valle Pêssego

Pedido: `1x sashimi salmão de 5 fatias, moqueca - apartamento 302. brigado`

- Esperado: `{"itens":[{"produto":"Sashimi de Salmão","quantidade":1,"tamanho":"5 fatias","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["moqueca"],"observacao_geral":"apartamento 302"}`
- Previsto: `{"itens":[{"produto":"Sashimi de Salmão","quantidade":1,"tamanho":"5 fatias","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["moqueca","apartamento 302"],"observacao_geral":"brigado"}`

## quantidade

### `teste-00052` — tipos: quantidade, tamanho

Cardápio: Suco de Limão; Marmita Lasanha à Bolonhesa; Mousse de Maracujá; Marmita Strogonoff de Frango; Executivo de Frango; Schweppes Citrus Lata; H2OH Limão; Guaraná Zero Lata; Guaraná Antarctica 2L; Fanta Laranja Lata

Pedido: `Boa noite, queria duas lazanha
2 executivo frango sem vinagrete tmj`

- Esperado: `{"itens":[{"produto":"Marmita Lasanha à Bolonhesa","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Executivo de Frango","quantidade":2,"tamanho":null,"adicionar":[],"remover":["vinagrete"],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Marmita Lasanha à Bolonhesa","quantidade":2,"tamanho":"P","adicionar":[],"remover":[],"observacao":null},{"produto":"Executivo de Frango","quantidade":1,"tamanho":null,"adicionar":[],"remover":["vinagrete"],"observacao":"tmj"}],"nao_encontrados":[],"observacao_geral":null}`

### `teste-00088` — tipos: quantidade

Cardápio: Marmita Lasanha à Bolonhesa; Executivo de Frango; Marmita Strogonoff de Frango; Mousse de Maracujá; Suco de Limão; Cerveja Brahma Lata; Cerveja Original 600ml; Suco Del Valle Pêssego; Coca-Cola Zero Lata; Chá Mate Leão

Pedido: `queria 4 cocacola zero lata, 2 executivo frango, uma dúzia de suco del valle pêssego 🔥`

- Esperado: `{"itens":[{"produto":"Coca-Cola Zero Lata","quantidade":4,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Executivo de Frango","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Suco Del Valle Pêssego","quantidade":12,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Coca-Cola Zero Lata","quantidade":4,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Executivo de Frango","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Suco Del Valle Pêssego","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":"dúzia"}],"nao_encontrados":[],"observacao_geral":null}`

## tamanho

### `teste-00007` — tipos: tamanho

Cardápio: Pizza Toscana; Pizza Lombo; Pizza Calabresa; Pão de Alho; Pizza Banana com Canela; Guaraná Antarctica Lata; Suco Del Valle Uva; Cerveja Original 600ml; Cerveja Heineken Long Neck

Pedido: `Me manda 2 Pizza Toscana família e quatro pãoziho de alho e 4 suco del valle uva`

- Esperado: `{"itens":[{"produto":"Pizza Toscana","quantidade":2,"tamanho":"Grande","adicionar":[],"remover":[],"observacao":null},{"produto":"Pão de Alho","quantidade":4,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Suco Del Valle Uva","quantidade":4,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Toscana","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pão de Alho","quantidade":4,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Suco Del Valle Uva","quantidade":4,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `teste-00051` — tipos: tamanho

Cardápio: Copo da Felicidade; Creme de Ninho; Açaí com Nutella; Barca de Açaí; Coca-Cola Zero Lata; Suco Del Valle Uva; Cerveja Brahma Lata; Guaraná Antarctica 2L

Pedido: `Oi! 1x Creme de Ninho de meio litro, dois copo felicidade 500ml + nutella + morango, 2 bara de acai vlw`

- Esperado: `{"itens":[{"produto":"Creme de Ninho","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":[],"observacao":null},{"produto":"Copo da Felicidade","quantidade":2,"tamanho":"500ml","adicionar":["nutella","morango"],"remover":[],"observacao":null},{"produto":"Barca de Açaí","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Creme de Ninho","quantidade":1,"tamanho":"500ml","adicionar":[],"remover":[],"observacao":null},{"produto":"Copo da Felicidade","quantidade":2,"tamanho":null,"adicionar":["nutella","morango"],"remover":[],"observacao":null},{"produto":"Barca de Açaí","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

