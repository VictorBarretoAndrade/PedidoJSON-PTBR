# Erros reais — (d) fine-tunado + guardrails

Conjunto: Teste externo (pedidos gerados por outro LLM, revisados à mão). 53 de 150 pedidos não tiveram acerto exato; abaixo, 15 deles, escolhidos de forma determinística (rodízio entre os tipos de erro, na ordem do arquivo). Gerado automaticamente por `avaliar.py`.

Contagem de tipos entre TODOS os erros deste conjunto:

- modificação (adicionar/remover): 39
- tamanho: 18
- nao_encontrados (fora do cardápio / ambíguo): 12
- quantidade: 11
- item a mais / produto errado: 7
- item faltando: 2

## item a mais / produto errado

### `real-020` — tipos: item a mais / produto errado, modificação (adicionar/remover), nao_encontrados (fora do cardápio / ambíguo), quantidade, tamanho

Cardápio: X-Burguer; X-Salada; X-Bacon; X-Tudo; Batata Frita; Onion Rings; Coca-Cola Lata; Coca-Cola Zero Lata; Guaraná Lata; Água sem Gás

Pedido: `tres x-burguer, todos com cheddar extra. em um deles põe picles. e tres refrigerantes lata`

- Esperado: `{"itens":[{"produto":"X-Burguer","quantidade":3,"tamanho":null,"adicionar":["cheddar"],"remover":[],"observacao":"um deles com picles"}],"nao_encontrados":["tres refrigerantes lata"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"X-Burguer","quantidade":3,"tamanho":null,"adicionar":["cheddar"],"remover":[],"observacao":null},{"produto":"X-Burguer","quantidade":1,"tamanho":null,"adicionar":["picles"],"remover":[],"observacao":null},{"produto":"Coca-Cola Lata","quantidade":3,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `real-031` — tipos: item a mais / produto errado, nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Pizza Calabresa; Pizza Mussarela; Pizza Frango com Catupiry; Pizza Portuguesa; Pizza Marguerita; Calzone de Presunto e Queijo; Coca-Cola 2L; Guaraná Antarctica 2L; Cerveja Heineken Long Neck

Pedido: `1 pizza portuguesa G sem pimentão, 1 pizza quatro queijos M e 1 refri 2L`

- Esperado: `{"itens":[{"produto":"Pizza Portuguesa","quantidade":1,"tamanho":"Grande","adicionar":[],"remover":["pimentão"],"observacao":null}],"nao_encontrados":["pizza quatro queijos M","refri 2L"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Portuguesa","quantidade":1,"tamanho":"Grande","adicionar":[],"remover":["pimentão"],"observacao":null},{"produto":"Pizza Marguerita","quantidade":1,"tamanho":"Média","adicionar":[],"remover":[],"observacao":null},{"produto":"Coca-Cola 2L","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `real-040` — tipos: item a mais / produto errado, modificação (adicionar/remover), tamanho

Cardápio: Pizza Calabresa; Pizza Mussarela; Pizza Frango com Catupiry; Pizza Portuguesa; Pizza Marguerita; Calzone de Presunto e Queijo; Coca-Cola 2L; Guaraná Antarctica 2L; Cerveja Heineken Long Neck

Pedido: `quero 2 pizza brotinho de frango com catupiry, nas duas tira o catupiry e poe mussarela. mais uma heineken`

- Esperado: `{"itens":[{"produto":"Pizza Frango com Catupiry","quantidade":2,"tamanho":"Brotinho","adicionar":["mussarela"],"remover":["catupiry"],"observacao":null},{"produto":"Cerveja Heineken Long Neck","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Frango com Catupiry","quantidade":2,"tamanho":null,"adicionar":[],"remover":["catupiry"],"observacao":null},{"produto":"Pizza Mussarela","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Cerveja Heineken Long Neck","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `real-043` — tipos: item a mais / produto errado, nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Pizza Calabresa; Pizza Mussarela; Pizza Frango com Catupiry; Pizza Portuguesa; Pizza Marguerita; Calzone de Presunto e Queijo; Coca-Cola 2L; Guaraná Antarctica 2L; Cerveja Heineken Long Neck

Pedido: `manda uma pizza de peperoni grande e um calzone`

- Esperado: `{"itens":[{"produto":"Calzone de Presunto e Queijo","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["pizza de peperoni grande"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Marguerita","quantidade":1,"tamanho":"Grande","adicionar":[],"remover":[],"observacao":null},{"produto":"Calzone de Presunto e Queijo","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

## item faltando

### `real-008` — tipos: item faltando, modificação (adicionar/remover), nao_encontrados (fora do cardápio / ambíguo), quantidade, tamanho

Cardápio: X-Burguer; X-Salada; X-Bacon; X-Tudo; Batata Frita; Onion Rings; Coca-Cola Lata; Coca-Cola Zero Lata; Guaraná Lata; Água sem Gás

Pedido: `quero uma porcao de batata frita e uma de cebola empanada, as duas pequenas, mais uma fanta laranja`

- Esperado: `{"itens":[{"produto":"Batata Frita","quantidade":1,"tamanho":"P","adicionar":[],"remover":[],"observacao":null},{"produto":"Onion Rings","quantidade":1,"tamanho":"P","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["fanta laranja"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Batata Frita","quantidade":1,"tamanho":"P","adicionar":[],"remover":[],"observacao":null},{"produto":"Batata Frita","quantidade":1,"tamanho":"P","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["cebola empanada","fanta laranja"],"observacao_geral":null}`

### `real-021` — tipos: item faltando, nao_encontrados (fora do cardápio / ambíguo)

Cardápio: X-Burguer; X-Salada; X-Bacon; X-Tudo; Batata Frita; Onion Rings; Coca-Cola Lata; Coca-Cola Zero Lata; Guaraná Lata; Água sem Gás

Pedido: `oi quero um x bacon, tira o bacon e coloca calabresa no lugar kkk e uma coca lata`

- Esperado: `{"itens":[{"produto":"X-Bacon","quantidade":1,"tamanho":null,"adicionar":["calabresa"],"remover":["bacon"],"observacao":null},{"produto":"Coca-Cola Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"X-Bacon","quantidade":1,"tamanho":null,"adicionar":["calabresa"],"remover":["bacon"],"observacao":null}],"nao_encontrados":["coca lata"],"observacao_geral":null}`

## modificação (adicionar/remover)

### `real-002` — tipos: modificação (adicionar/remover)

Cardápio: X-Burguer; X-Salada; X-Bacon; X-Tudo; Batata Frita; Onion Rings; Coca-Cola Lata; Coca-Cola Zero Lata; Guaraná Lata; Água sem Gás

Pedido: `opa boa noite, vê um x tudo caprichado no bacon, uma batata media e um guarana lata. troco pra 50 por favor`

- Esperado: `{"itens":[{"produto":"X-Tudo","quantidade":1,"tamanho":null,"adicionar":["bacon"],"remover":[],"observacao":null},{"produto":"Batata Frita","quantidade":1,"tamanho":"M","adicionar":[],"remover":[],"observacao":null},{"produto":"Guaraná Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":"troco pra 50"}`
- Previsto: `{"itens":[{"produto":"X-Tudo","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":"caprichado no bacon"},{"produto":"Batata Frita","quantidade":1,"tamanho":"M","adicionar":[],"remover":[],"observacao":null},{"produto":"Guaraná Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":"troco pra 50"}`

### `real-006` — tipos: modificação (adicionar/remover)

Cardápio: X-Burguer; X-Salada; X-Bacon; X-Tudo; Batata Frita; Onion Rings; Coca-Cola Lata; Coca-Cola Zero Lata; Guaraná Lata; Água sem Gás

Pedido: `1 xtudo s/ milho s/ ervilha, 1 coca normal e 1 agua`

- Esperado: `{"itens":[{"produto":"X-Tudo","quantidade":1,"tamanho":null,"adicionar":[],"remover":["milho","ervilha"],"observacao":null},{"produto":"Coca-Cola Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Água sem Gás","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"X-Tudo","quantidade":1,"tamanho":null,"adicionar":[],"remover":["milho"],"observacao":"s/ ervilha"},{"produto":"Coca-Cola Lata","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Água sem Gás","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `real-010` — tipos: modificação (adicionar/remover), quantidade, tamanho

Cardápio: X-Burguer; X-Salada; X-Bacon; X-Tudo; Batata Frita; Onion Rings; Coca-Cola Lata; Coca-Cola Zero Lata; Guaraná Lata; Água sem Gás

Pedido: `2 x tudo, um completo e o outro tira a maionese e o tomate. manda bastante sachê de ketchup e mostarda`

- Esperado: `{"itens":[{"produto":"X-Tudo","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":"um deles sem maionese e sem tomate"}],"nao_encontrados":[],"observacao_geral":"mandar bastante sachê de ketchup e mostarda"}`
- Previsto: `{"itens":[{"produto":"X-Tudo","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"X-Tudo","quantidade":1,"tamanho":null,"adicionar":[],"remover":["maionese","tomate"],"observacao":null}],"nao_encontrados":[],"observacao_geral":"manda bastante sachê de ketchup e mostarda"}`

## nao_encontrados (fora do cardápio / ambíguo)

### `real-095` — tipos: nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Combo Salmão 20 Peças; Combo Casal 40 Peças; Temaki Filadélfia; Temaki Salmão Grelhado; Hot Roll; Yakisoba Tradicional; Sunomono; Rolinho Primavera de Queijo; Schweppes Citrus Lata; Coca-Cola Lata

Pedido: `oi! manda um combo salmão 20 peças, um hot roll de 8 e duas schweppes citrus. manda 3 pares de hashi`

- Esperado: `{"itens":[{"produto":"Combo Salmão 20 Peças","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Hot Roll","quantidade":1,"tamanho":"8 unidades","adicionar":[],"remover":[],"observacao":null},{"produto":"Schweppes Citrus Lata","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":"mandar 3 pares de hashi"}`
- Previsto: `{"itens":[{"produto":"Combo Salmão 20 Peças","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Hot Roll","quantidade":1,"tamanho":"8 unidades","adicionar":[],"remover":[],"observacao":null},{"produto":"Schweppes Citrus Lata","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["hashi"],"observacao_geral":null}`

### `real-139` — tipos: nao_encontrados (fora do cardápio / ambíguo)

Cardápio: Pão na Chapa; Misto Quente; Pão de Queijo; Coxinha de Frango; Café Expresso; Pingado; Suco de Maracujá; Fatia de Bolo de Cenoura

Pedido: `manda cinco coxinhas de frango, manda ketchup e pimenta, e um refrigerante lata`

- Esperado: `{"itens":[{"produto":"Coxinha de Frango","quantidade":5,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["refrigerante lata"],"observacao_geral":"mandar ketchup e pimenta"}`
- Previsto: `{"itens":[{"produto":"Coxinha de Frango","quantidade":5,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":["ketchup","pimenta","refrigerante lata"],"observacao_geral":null}`

## quantidade

### `real-049` — tipos: quantidade, tamanho

Cardápio: Pizza Calabresa; Pizza Mussarela; Pizza Frango com Catupiry; Pizza Portuguesa; Pizza Marguerita; Calzone de Presunto e Queijo; Coca-Cola 2L; Guaraná Antarctica 2L; Cerveja Heineken Long Neck

Pedido: `me vê uma pizza de calabresa, uma de portuguesa (as duas tamanho família) e duas cocas de 2l. na calabresa tira a azeitona`

- Esperado: `{"itens":[{"produto":"Pizza Calabresa","quantidade":1,"tamanho":"Família","adicionar":[],"remover":["azeitona"],"observacao":null},{"produto":"Pizza Portuguesa","quantidade":1,"tamanho":"Família","adicionar":[],"remover":[],"observacao":null},{"produto":"Coca-Cola 2L","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Calabresa","quantidade":1,"tamanho":null,"adicionar":[],"remover":["azeitona"],"observacao":null},{"produto":"Pizza Portuguesa","quantidade":2,"tamanho":"Família","adicionar":[],"remover":[],"observacao":null},{"produto":"Coca-Cola 2L","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

## tamanho

### `real-028` — tipos: tamanho

Cardápio: Pizza Calabresa; Pizza Mussarela; Pizza Frango com Catupiry; Pizza Portuguesa; Pizza Marguerita; Calzone de Presunto e Queijo; Coca-Cola 2L; Guaraná Antarctica 2L; Cerveja Heineken Long Neck

Pedido: `quero uma brotinho de mussarela bem assada, um calzone de presunto e queijo e duas heineken`

- Esperado: `{"itens":[{"produto":"Pizza Mussarela","quantidade":1,"tamanho":"Brotinho","adicionar":[],"remover":[],"observacao":"bem assada"},{"produto":"Calzone de Presunto e Queijo","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Cerveja Heineken Long Neck","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Pizza Mussarela","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":"bem assada"},{"produto":"Calzone de Presunto e Queijo","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Cerveja Heineken Long Neck","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":null}`

### `real-035` — tipos: tamanho

Cardápio: Pizza Calabresa; Pizza Mussarela; Pizza Frango com Catupiry; Pizza Portuguesa; Pizza Marguerita; Calzone de Presunto e Queijo; Coca-Cola 2L; Guaraná Antarctica 2L; Cerveja Heineken Long Neck

Pedido: `duas coca 2 litros, um guaraná 2 litros, tres pizzas grandes de frango c/ catupiry e duas grandes de mussarela. é pra festa, manda rápido pfvr!`

- Esperado: `{"itens":[{"produto":"Coca-Cola 2L","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Guaraná Antarctica 2L","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Frango com Catupiry","quantidade":3,"tamanho":"Grande","adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Mussarela","quantidade":2,"tamanho":"Grande","adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":"pedido para festa, urgência na entrega"}`
- Previsto: `{"itens":[{"produto":"Coca-Cola 2L","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Guaraná Antarctica 2L","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Frango com Catupiry","quantidade":3,"tamanho":null,"adicionar":[],"remover":[],"observacao":null},{"produto":"Pizza Mussarela","quantidade":2,"tamanho":null,"adicionar":[],"remover":[],"observacao":null}],"nao_encontrados":[],"observacao_geral":"é pra festa, manda rápido"}`

### `real-086` — tipos: tamanho

Cardápio: Combo Salmão 20 Peças; Combo Casal 40 Peças; Temaki Filadélfia; Temaki Salmão Grelhado; Hot Roll; Yakisoba Tradicional; Sunomono; Rolinho Primavera de Queijo; Schweppes Citrus Lata; Coca-Cola Lata

Pedido: `quero uma porção de hot roll (não sei quantas vem, manda a maior) bem crocante e um ceviche de tilápia`

- Esperado: `{"itens":[{"produto":"Hot Roll","quantidade":1,"tamanho":"16 unidades","adicionar":[],"remover":[],"observacao":"bem crocante"}],"nao_encontrados":["ceviche de tilápia"],"observacao_geral":null}`
- Previsto: `{"itens":[{"produto":"Hot Roll","quantidade":1,"tamanho":null,"adicionar":[],"remover":[],"observacao":"bem crocante"}],"nao_encontrados":["ceviche de tilápia"],"observacao_geral":null}`

