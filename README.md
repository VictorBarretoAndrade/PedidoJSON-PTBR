# PedidoJSON PT-BR

Um LLM pequeno (Qwen2.5-1.5B-Instruct + LoRA) que recebe o **cardápio** de um estabelecimento e um **pedido em texto livre, em português**, e devolve um **JSON validado**, usando só produtos que existem no cardápio.

> **English summary.** PedidoJSON PT-BR fine-tunes a 1.5B open model (Qwen2.5-1.5B-Instruct, Apache-2.0) with LoRA to turn a restaurant menu plus a free-text Brazilian-Portuguese food order into schema-validated JSON (items, quantities, sizes, add/remove modifiers, notes, and an explicit list of items not found on the menu). Training data is 100% synthetic, produced by a deterministic generator that renders the label and the text together, so labels are correct by construction. Test menus and most test products never appear in training. Four systems are compared on the same data: base zero-shot, base few-shot, fine-tuned, and fine-tuned + guardrails (Pydantic validation, menu check, one retry). A small hand-written real test set is evaluated separately. Every number below is produced by `avaliar.py`; see Limitations.

**Links:** [modelo (adaptador LoRA)](https://huggingface.co/VictorGoncalves/pedidojson-ptbr-qwen2.5-1.5b-lora) · [dataset sintético](https://huggingface.co/datasets/VictorGoncalves/pedidojson-ptbr-sintetico) · [demo no Colab](https://colab.research.google.com/drive/1RubIJ6ECQkKx-yexSc2vuUfqixVgQ7gF) (GPU T4 gratuita; o Space do Hugging Face exige plano PRO para apps Gradio).

## Resultados

<!-- METRICAS:INICIO -->
- Modelo base: `Qwen/Qwen2.5-1.5B-Instruct`; adaptador: `outputs/adaptador` (70.5 MB)
- Hardware: GPU NVIDIA GeForce RTX 3060; CPU Intel64 Family 6 Model 183 Stepping 1, GenuineIntel (14 threads)
- Decodificação gulosa (greedy), repetition_penalty=1.0, max_new_tokens=512

### Teste sintético (cardápios não vistos no treino) (n = 500)

| Sistema | JSON válido | Schema ok | Acerto exato | Item P | Item R | Item F1 | Produto alucinado | Recall não-encontrados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| (a) base zero-shot | 97.4% | 16.8% | **0.6%** | 29.5% | 7.4% | 11.8% | 26.5% | 1.1% |
| (b) base few-shot (3 ex.) | 100.0% | 94.4% | **16.8%** | 52.8% | 46.0% | 49.1% | 15.5% | 23.3% |
| (c) fine-tunado (LoRA) | 100.0% | 100.0% | **85.8%** | 96.9% | 96.2% | 96.5% | 0.3% | 84.1% |
| (d) fine-tunado + guardrails | 100.0% | 100.0% | **86.2%** | 97.2% | 96.2% | 96.7% | 0.0% | 85.2% |

Guardrails: (d) fine-tunado + guardrails: retentativas 0.0%, fallback vazio 0.0%.

Itens no ouro: 1190; termos em `nao_encontrados` no ouro: 189.

### Teste externo (pedidos gerados por outro LLM, revisados à mão) (n = 150)

| Sistema | JSON válido | Schema ok | Acerto exato | Item P | Item R | Item F1 | Produto alucinado | Recall não-encontrados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| (a) base zero-shot | 98.0% | 13.3% | **2.0%** | 28.0% | 4.5% | 7.8% | 22.0% | 0.0% |
| (b) base few-shot (3 ex.) | 100.0% | 86.7% | **11.3%** | 47.1% | 41.4% | 44.1% | 10.7% | 26.7% |
| (c) fine-tunado (LoRA) | 100.0% | 100.0% | **61.3%** | 78.9% | 83.5% | 81.1% | 0.0% | 80.0% |
| (d) fine-tunado + guardrails | 100.0% | 100.0% | **64.7%** | 80.4% | 85.1% | 82.7% | 0.0% | 80.0% |

Guardrails: (d) fine-tunado + guardrails: retentativas 0.0%, fallback vazio 0.0%.

Itens no ouro: 309; termos em `nao_encontrados` no ouro: 45.

### Latência por pedido (segundos, média / p95, batch = 1)

| Sistema | GPU | CPU |
|---|---:|---:|
| (a) base zero-shot | 1.93 / 4.20 | 26.93 / 63.96 |
| (b) base few-shot (3 ex.) | 2.12 / 3.88 | 35.46 / 54.33 |
| (c) fine-tunado (LoRA) | 2.08 / 3.33 | 26.90 / 46.00 |
| (d) fine-tunado + guardrails | 2.13 / 3.74 | 26.89 / 45.86 |

Latência medida nos primeiros 50 pedidos do teste sintético (GPU) e 10 (CPU), um de cada vez, incluindo tokenização e (no sistema d) pós-processamento e eventual nova tentativa. Em (c)/(d) o adaptador LoRA foi fundido ao modelo (merge) antes de medir.

Definições das métricas: ver `pedidojson/metricas.py` e a seção Avaliação do README.
<!-- METRICAS:FIM -->

Erros reais do melhor sistema, agrupados por tipo: [results/erros.md](results/erros.md). Predições de todos os sistemas: `results/predicoes/`.

## O problema

Entrada: cardápio + pedido.

```
CARDÁPIO:
- X-Burguer
- X-Tudo
- Batata Frita (tamanhos: P, M, G)
- Coca-Cola Lata
- Coca-Cola Zero Lata
- Guaraná Lata

PEDIDO:
manda 2 x burguer sem cebola, uma batata grande e duas coca zero. a do meu filho sem picles
```

Saída:

```json
{
  "itens": [
    {"produto": "X-Burguer", "quantidade": 2, "tamanho": null, "adicionar": [], "remover": ["cebola"], "observacao": "um deles sem picles"},
    {"produto": "Batata Frita", "quantidade": 1, "tamanho": "G", "adicionar": [], "remover": [], "observacao": null},
    {"produto": "Coca-Cola Zero Lata", "quantidade": 2, "tamanho": null, "adicionar": [], "remover": [], "observacao": null}
  ],
  "nao_encontrados": [],
  "observacao_geral": null
}
```

Regras do schema ([pedidojson/schema.py](pedidojson/schema.py), Pydantic, `extra="forbid"`):

- `produto` é **exatamente** um nome do cardápio. O que não existe no cardápio vai para `nao_encontrados`, com o texto que o cliente usou.
- Um termo genérico que serve para mais de um produto do cardápio (ex.: "refri" quando há três refrigerantes) também vai para `nao_encontrados`. O sistema não escolhe por conta própria: quem chama a API deve perguntar ao cliente. Se o termo serve para um produto só, ele é resolvido.
- `quantidade` é um inteiro ≥ 1 ("duas" → 2, "meia dúzia" → 6). `tamanho` só aparece se o produto tem tamanhos e o cliente disse qual; senão, `null`.
- `remover` e `adicionar` trazem os ingredientes em minúsculas; `observacao` traz instruções do item, inclusive modificações que valem só para parte das unidades; `observacao_geral` traz instruções do pedido inteiro (troco, entrega, talheres).

O mesmo schema valida os dados gerados, as saídas dos modelos e as métricas.

## Como reproduzir

Requisitos: Python 3.12 e uma GPU NVIDIA com ≥ 8 GB (testado numa RTX 3060 12 GB com o processo limitado a 8 GB; ver abaixo). O código também roda no Colab T4, que usa fp16 em vez de bf16.

```bash
python -m venv .venv
```

```bash
.venv/Scripts/python -m pip install torch --index-url https://download.pytorch.org/whl/cu130
```

```bash
.venv/Scripts/python -m pip install -r requirements.txt
```

(No Linux/Colab use `.venv/bin/python`.) Com `make`:

```bash
make dados
```

```bash
make treino
```

```bash
make avaliacao
```

Sem `make` (ex.: Windows), os comandos equivalentes são:

| Etapa | Comando |
|---|---|
| Dados | `python gerar_dados.py` |
| Treino | `python treinar.py --limitar-vram-gb 8` |
| Avaliação | `python avaliar.py --adaptador outputs/adaptador --saida results` |
| README | `python atualizar_readme.py` |
| Testes | `python -m pytest -q` |
| Validar teste externo | `python validar_teste_real.py` |
| Space local | `python app.py` |
| MVP rápido | `make mvp` (600 exemplos, 1 época, 100 pedidos de teste) |

Tudo usa seed fixa (42). Com as mesmas versões de bibliotecas e a mesma GPU, os dados são idênticos byte a byte; o treino e a geração em GPU podem variar levemente entre placas/drivers.

## Dados

[gerar_dados.py](gerar_dados.py) + [pedidojson/gerador.py](pedidojson/gerador.py) geram o pedido e o rótulo **ao mesmo tempo**: primeiro sorteiam a estrutura (produtos, quantidades, tamanhos, modificações), depois a "escrevem" em português informal. O rótulo nunca é inferido do texto, então está correto por construção, e todo exemplo é revalidado contra o schema e o cardápio antes de ser salvo.

- **Seis tipos de estabelecimento**, em [pedidojson/catalogo.py](pedidojson/catalogo.py): hamburgueria, pizzaria, japonês, açaí, marmitaria e farmácia/mercado, mais um conjunto de bebidas comum a todos.
- **Variações:** apelidos e gírias ("x tudo", "refri", "coca", "marmitex", "pf"), erros de digitação, números por extenso, "meia dúzia", "2x", vários itens por frase (vírgula, "e", "+", quebra de linha), remoções e adicionais, observações do item e do pedido, emojis, CAIXA ALTA e minúsculas.
- **Casos difíceis:**
  - Item fora do cardápio, incluindo negativos difíceis: um produto da mesma categoria ou uma bebida que existe em outros cardápios mas não neste, como pedir "fanta uva" onde não há Fanta Uva.
  - Termo genérico ambíguo.
  - Tamanho omitido.
  - O mesmo produto duas vezes com modificações diferentes ("um sem cebola e outro normal").
- **Separação por cardápio e por produto:** os produtos de cada categoria são divididos em treino, validação e teste (60/20/20). Os cardápios de validação e teste são montados só com produtos do seu split, mais itens "comuns" como Batata Frita e as bebidas, que existem em qualquer lugar. Termos usados como "fora do cardápio" também respeitam o split, para não vazar nomes de produtos de teste no treino.
- **Checagem de ambiguidade:** um apelido que serviria para dois produtos do mesmo cardápio nunca é usado como referência a um deles.

<!-- DADOS:INICIO -->
| Split | Pedidos | Cardápios | Itens | Com item fora do cardápio | Com termo ambíguo | Tamanho omitido | Com erro de digitação | Produtos nunca vistos no treino |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| treino | 4000 | 120 | 9980 | 992 | 454 | 903 | 1392 | — |
| validação | 500 | 30 | 1255 | 126 | 53 | 76 | 162 | 31 de 52 |
| teste | 500 | 30 | 1190 | 118 | 55 | 66 | 195 | 31 de 52 |
<!-- DADOS:FIM -->

Nenhum texto de pedido de validação ou teste é idêntico a um do treino (checado em `gerar_dados.py`).

### Teste externo (gerado por outro LLM, revisado à mão)

O conjunto em `data/teste_real.jsonl` tem **150 pedidos em 6 cardápios próprios** (hamburgueria, pizzaria, açaí,
japonês, marmitaria e padaria; padaria não existe no treino). Os pedidos e rótulos foram **escritos por outro LLM**,
não pelo gerador deste projeto, e revisados à mão; o conjunto nunca entra no treino. Ele mede o modelo fora do estilo
do gerador sintético, mas **não são pedidos reais de clientes**.

Na revisão, 9 rótulos de tamanho foram trocados para `null`: produtos de tamanho único (Calzone, Vitamina de Açaí) que
o cliente não especificou. A regra do schema é `null` quando o tamanho não é dito.

Um teste com pedidos reais de clientes, escrito ou coletado por pessoas, ainda falta. O formato é o mesmo:

1. Copie [data/teste_real_cardapios_template.json](data/teste_real_cardapios_template.json) para `data/teste_real_cardapios.json` e escreva seus cardápios (nome exato e tamanhos de cada produto).
2. Copie [data/teste_real_template.jsonl](data/teste_real_template.jsonl) para `data/teste_real.jsonl` e escreva uma linha por pedido: `id`, `cardapio_id`, `pedido` (o texto como um cliente escreveria) e `rotulo` (a resposta certa, seguindo as regras do schema acima). A linha marcada com `"_exemplo": true` é ignorada.
3. Rode `python validar_teste_real.py`. Ele checa o JSON, o schema, se produtos e tamanhos existem no cardápio, ids repetidos e se algum texto é idêntico a um pedido do treino.
4. Rode `python avaliar.py`: o conjunto real é avaliado automaticamente e aparece numa tabela separada.

Dica: varie o estilo (mensagens curtas, longas, áudio transcrito, erros de digitação) e inclua pedidos com item fora do cardápio e termos ambíguos, porque é aí que os sistemas mais erram.

## Modelo e treino

**Por que Qwen2.5-1.5B-Instruct:**

- Licença Apache-2.0.
- É o maior modelo instruct na faixa de 0,5B a 1,5B com bom desempenho em português e chat template estável.
- Não tem modo "thinking", que gastaria tokens e complicaria a extração.
- Treina em 8 GB com LoRA em bf16, sem precisar de quantização.

Alternativas consideradas:

- **Qwen2.5-0.5B:** menor, mas fraco para seguir o schema.
- **Qwen3-0.6B / Qwen3.5-0.8B:** Apache-2.0 e mais novos, ficam como próximo experimento.
- **Gemma 3 1B e Llama 3.2 1B:** licenças com restrições de uso.
- **SmolLM:** pouco português.

Treino em [treinar.py](treinar.py):

- **Bibliotecas:** `transformers` + `peft` + `trl` (`SFTTrainer`).
- **Formato:** dataset conversacional prompt/completion com o chat template do modelo. O prompt de sistema é o mesmo dos 4 sistemas avaliados, em [pedidojson/prompt.py](pedidojson/prompt.py).
- **Loss só sobre a resposta** (`completion_only_loss`): o script confere a máscara antes de treinar e aborta se tokens do prompt entrarem na loss.
- **Limite de VRAM:** `--limitar-vram-gb 8` limita a memória do processo, para provar que o treino cabe numa GPU de 8 GB (RTX 4060 notebook).

<!-- TREINO:INICIO -->
| Item | Valor |
|---|---|
| Modelo base | `Qwen/Qwen2.5-1.5B-Instruct` |
| Exemplos de treino | 4000 |
| Épocas / passos | 2 / 500 |
| Batch efetivo | 16 (2 × acumulação 8) |
| Learning rate | 0.0002 (cosseno, warmup 5%) |
| LoRA | r=16, alpha=32, dropout=0.05, módulos: all-linear |
| Precisão | bf16, gradient checkpointing |
| Comprimento | média 817 tokens, máx. 1073 (limite 1536, nada truncado) |
| Tempo de treino | 110.2 min (NVIDIA GeForce RTX 3060) |
| VRAM (pico) | 7.96 GB reservada / 5.4 GB alocada, com o processo limitado a 8.0 GB |
| Loss de validação final | 0.0100 |
| Tamanho do adaptador | 70.5 MB |
| Seed | 42 |
| Versões | torch 2.14.1+cu130, transformers 5.23.0, peft 0.21.3, trl 1.18.0, Python 3.12.4 |
<!-- TREINO:FIM -->

![Curvas de loss](results/curvas_loss.png)

## Avaliação

[avaliar.py](avaliar.py) compara quatro sistemas **nos mesmos pedidos**, com decodificação gulosa e `repetition_penalty=1.0`. O padrão do Qwen, 1,05, penaliza as chaves repetidas do JSON.

| Sistema | O que é |
|---|---|
| (a) base zero-shot | modelo base + prompt com schema e regras |
| (b) base few-shot | (a) + 3 exemplos fixos do treino, de categorias diferentes (ver `results/few_shot_ids.json`) |
| (c) fine-tunado | modelo base + adaptador LoRA, mesmo prompt de (a) |
| (d) fine-tunado + guardrails | (c) + pós-processamento: extrai o JSON, valida no Pydantic, corrige grafia de produto e tamanho quando é quase idêntica a um nome do cardápio, move produto inexistente para `nao_encontrados` e, se a saída for inválida, faz **uma** nova tentativa informando o erro. Se a segunda também falhar, devolve pedido vazio (contado em "fallback"). |

Métricas, definidas em [pedidojson/metricas.py](pedidojson/metricas.py) e cobertas por testes:

- **JSON válido**: a saída (sem cercas \`\`\`json) é JSON parseável. Texto em volta do JSON conta como inválido nos sistemas a–c.
- **Schema ok**: o JSON valida no modelo Pydantic (sem campos extras, tipos corretos). Saída fora do schema conta como **zero itens previstos**.
- **Acerto exato**: todos os itens e todos os `nao_encontrados` corretos.
- **Item P/R/F1**: micro, com multiconjuntos. Um item é a tupla (produto, quantidade, tamanho, {adicionar}, {remover}); as modificações são comparadas sem acento nem caixa. `observacao` não entra, por ser texto livre.
- **Produto alucinado**: fração dos itens previstos cujo `produto` não é um nome do cardápio.
- **Recall de não-encontrados**: casamento aproximado entre o texto previsto e o esperado (normalizado igual, contido, ou similaridade ≥ 0,8).
- **Latência**: por pedido, batch 1, média e p95, em GPU e CPU, num subconjunto do teste sintético. Em (c)/(d) o adaptador é fundido ao modelo antes de medir. O tamanho do adaptador vem do arquivo salvo.

`results/erros.md` lista 15 erros reais do melhor sistema, escolhidos por rodízio entre os tipos de erro, e a contagem de todos os tipos.

## Decisões técnicas

- **Gerador determinístico em vez de rotular com LLM:** rótulos corretos por construção e controle explícito da distribuição de casos difíceis. O custo é o texto menos natural que o de um humano, e por isso existe o teste externo, escrito por outro LLM.
- **Política para ambiguidade:** devolver em `nao_encontrados` em vez de chutar. Para delivery, errar o produto é pior do que pedir confirmação.
- **Guardrails fora do modelo:** a validação e a checagem contra o cardápio são código determinístico e testado. O modelo não precisa ser perfeito no formato, mas o guardrail não salva um produto *existente* escolhido errado.
- **LoRA em bf16 em vez de QLoRA:** o modelo de 1,5B cabe em 8 GB sem quantizar. Quantizar reduziria memória, mas complicaria a reprodução no Windows (bitsandbytes).
- **JSON compacto como alvo:** menos tokens gerados, logo menor latência. O app formata a saída para leitura.

## Limitações

- **Dados de treino 100% sintéticos.** O vocabulário, os apelidos e os padrões de frase vêm de listas escritas por uma pessoa. Pedidos reais têm construções que o gerador não cobre: pizza meio a meio, combos, "o de sempre", correções no meio da frase, áudio transcrito.
- **Não há teste com pedidos reais de clientes.** O teste externo tem só 150 pedidos e foi escrito por outro LLM (revisado à mão): tem estilo diferente do gerador, mas não é linguagem de cliente de verdade, e os números têm intervalo de confiança largo.
- **Só português do Brasil.** Os cardápios são inspirados em estabelecimentos brasileiros comuns, e as marcas aparecem só como nomes de produto.
- O teste sintético mede generalização para cardápios e produtos novos **dentro dos mesmos seis tipos de estabelecimento**, não para tipos novos.
- `observacao` e `observacao_geral` não entram no acerto exato, porque são texto livre.
- A latência em CPU é alta para um modelo de 1,5B com `generate` do transformers. Não houve otimização (quantização, ONNX, llama.cpp).

### Usos não recomendados

- Fechar pedidos ou cobrar clientes **sem confirmação humana** ou sem uma tela de revisão do pedido.
- Pedidos de farmácia como **orientação de saúde**: o modelo só copia o que o cliente escreveu e não sabe nada de dosagem ou interação.
- Outros idiomas ou domínios fora de pedidos de delivery.

## Estrutura do repositório

```
gerar_dados.py          dados sintéticos (treino/validação/teste) + estatísticas
treinar.py              LoRA com SFTTrainer, curvas de loss, VRAM e tempo
avaliar.py              4 sistemas x (teste sintético, teste externo); results/metricas.md e erros.md
app.py                  Space Gradio (sistema d)
validar_teste_real.py   checa o formato do teste externo/real
atualizar_readme.py     copia os números de results/ para este README
pedidojson/             schema, catálogo, gerador, prompt, métricas, guardrails
tests/                  pytest: schema, gerador, métricas e guardrails
data/                   dados gerados, teste externo e templates
results/                métricas, erros, predições, logs e gráfico do treino (results/mvp: rodada MVP, feita com uma versão anterior do gerador; `make mvp` hoje usa os dados novos e não reproduz esses números)
```
