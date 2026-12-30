"""Monta as pastas para publicar no Hugging Face (NÃO publica nada).

    hf/modelo/   adaptador LoRA + model card
    hf/dataset/  dados sintéticos + dataset card
    hf/space/    app Gradio + pacote pedidojson + requirements

Os números dos cards vêm de results/ (metricas.md, treino_info.json) e data/estatisticas.json.

Uso:
    python preparar_hf.py --usuario SEU_USUARIO_HF
Depois, para publicar (exige `hf auth login`; o `hf upload` cria o repositório se ele não existir):
    hf upload SEU_USUARIO_HF/pedidojson-ptbr-qwen2.5-1.5b-lora hf/modelo . --repo-type model
    hf upload SEU_USUARIO_HF/pedidojson-ptbr-sintetico hf/dataset . --repo-type dataset
    hf upload SEU_USUARIO_HF/pedidojson-ptbr hf/space . --repo-type space
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

REPO_MODELO = "pedidojson-ptbr-qwen2.5-1.5b-lora"
REPO_DATASET = "pedidojson-ptbr-sintetico"

from atualizar_readme import bloco_dados, bloco_metricas, bloco_treino
from notebook_colab import notebook
from pedidojson.prompt import SYSTEM

HF = "https://huggingface.co"
SEM_REAL = "Ainda não há teste real; todos os números são do teste sintético."
COM_REAL = (
    "O teste externo é **pequeno** (150 pedidos, 6 cardápios) e foi **escrito por outro LLM** e revisado por uma pessoa: "
    "intervalo de confiança largo, e o estilo de um LLM não é o de clientes de verdade. **Ainda não há teste com pedidos "
    "reais de clientes.**"
)

LIMITACOES = """## Limitações

- Treinado só com dados **sintéticos**, gerados por regras escritas por uma pessoa: o vocabulário e o estilo dos pedidos são mais limitados que os reais (sem pizza meio a meio, combos, "o de sempre", correções no meio da frase).
- __TESTE_REAL__
- Só **português do Brasil** e seis tipos de estabelecimento (hamburgueria, pizzaria, japonês, açaí, marmitaria, farmácia/mercado).
- Os guardrails garantem JSON válido e produtos existentes, mas **não** corrigem um produto existente escolhido errado.

## Usos não recomendados

- Fechar pedidos ou cobrar clientes sem confirmação humana ou tela de revisão.
- Pedidos de farmácia como orientação de saúde: o modelo só copia o que foi escrito.
- Outros idiomas ou domínios.
"""


def tem_teste_real(res: Path) -> bool:
    return "Teste externo" in (res / "metricas.md").read_text(encoding="utf-8")


def limitacoes(res: Path) -> str:
    return LIMITACOES.replace("__TESTE_REAL__", COM_REAL if tem_teste_real(res) else SEM_REAL)


USO = r'''```python
import json

from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

BASE = "Qwen/Qwen2.5-1.5B-Instruct"
ADAPTADOR = "__ADAPTADOR__"

# Prompt de sistema usado no treino (copiado de pedidojson/prompt.py). Use exatamente este texto.
SYSTEM = """__SYSTEM__"""

tok = AutoTokenizer.from_pretrained(BASE)
modelo = AutoModelForCausalLM.from_pretrained(BASE, dtype="auto", device_map="auto")
modelo = PeftModel.from_pretrained(modelo, ADAPTADOR).eval()

# Cardápio no formato do treino: uma linha "- Nome" por produto; tamanhos entre parênteses.
cardapio = [
    "X-Burguer",
    "X-Tudo",
    "Batata Frita (tamanhos: P, M, G)",
    "Coca-Cola Lata",
    "Coca-Cola Zero Lata",
]
pedido = "manda 2 x burguer sem cebola, uma batata grande e duas coca zero"
mensagem = "CARDÁPIO:\n" + "\n".join("- " + p for p in cardapio) + "\n\nPEDIDO:\n" + pedido

msgs = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": mensagem}]
entrada = tok.apply_chat_template(
    msgs, add_generation_prompt=True, return_tensors="pt", return_dict=True
).to(modelo.device)
saida = modelo.generate(**entrada, max_new_tokens=512, do_sample=False, repetition_penalty=1.0)
resposta = tok.decode(saida[0, entrada["input_ids"].shape[1]:], skip_special_tokens=True)
print(json.loads(resposta))
```'''


def uso(usuario: str) -> str:
    return USO.replace("__ADAPTADOR__", f"{usuario}/{REPO_MODELO}").replace("__SYSTEM__", SYSTEM)


def links(usuario: str, github: str | None, space: str | None) -> str:
    itens = [f"[dataset sintético]({HF}/datasets/{usuario}/{REPO_DATASET})"]
    if space:
        itens.append(f"[demo]({space})")
    if github:
        itens.append(f"[código e avaliação completa]({github})")
    return "Links: " + " · ".join(itens) + "."


def como_ler(res: Path) -> str:
    tem_real = tem_teste_real(res)
    real = (
        "- **Sintético × externo:** o teste externo tem 150 pedidos escritos por outro LLM (não pelo gerador deste "
        "projeto), com cardápios próprios, incluindo uma padaria, tipo de estabelecimento que não existe no treino. Os "
        "rótulos foram revisados à mão e o conjunto nunca entrou no treino. A diferença entre as duas tabelas mostra "
        "quanto o modelo depende do estilo do gerador sintético. Na revisão, 9 rótulos de tamanho foram trocados para "
        "`null` (produto de tamanho único que o cliente não especificou), para seguir a regra do schema."
        if tem_real else
        f"- **{SEM_REAL}**"
    )
    return f"""## Como ler estes números

- **O teste sintético é um teto.** O gerador escreve texto e rótulo com as mesmas regras; mesmo com cardápios e a maioria
  dos produtos nunca vistos no treino, os pedidos têm o estilo que o modelo viu no treino.
{real}
- **O 0% de produto alucinado no sistema (d) é garantido por construção:** o guardrail move para `nao_encontrados` todo
  produto que não está no cardápio. O que o treino conquistou é a queda do sistema (b) para o (c).
- **O erro que sobra não aparece como alucinação:** trocar um item fora do cardápio por um parecido que existe
  (ex.: "breja" → uma cerveja do cardápio). Ele aparece no recall de `nao_encontrados`.
- **Ruído conhecido nos rótulos:** em uma pequena parte dos pedidos, "lata" ou "açaí" foi rotulado como produto
  específico mesmo havendo outro produto com essa palavra no nome (ex.: Cerveja Brahma Lata, Barca de Açaí)."""


def demo(usuario: str, colab: str | None) -> str:
    abrir = (
        f"[![Abrir no Colab](https://colab.research.google.com/assets/colab-badge.svg)]({colab})"
        if colab else
        f"Baixe [`demo_colab.ipynb`]({HF}/{usuario}/{REPO_MODELO}/resolve/main/demo_colab.ipynb) e abra em "
        "https://colab.research.google.com (*Arquivo → Fazer upload de notebook*)."
    )
    return f"""## Demo (Google Colab, GPU gratuita)

{abrir}

No Colab, escolha *Ambiente de execução → Alterar o tipo → GPU T4* e depois *Executar tudo*. Em cerca de 3 minutos abre a
interface (campo de cardápio + pedido → JSON), com 3 exemplos prontos e um link público. O código da interface está na
pasta [`demo/`]({HF}/{usuario}/{REPO_MODELO}/tree/main/demo) deste repositório."""


INGLES_MODELO = """## In English

LoRA adapter that turns a **restaurant menu + a free-text order in Brazilian Portuguese** into **validated JSON**: items,
quantities, sizes, add-ons, removals, notes, and an explicit list of what is **not on the menu**.

| System (same base model, same orders) | Synthetic test, exact match (n = 500) | External test, exact match (n = 150) | External, invented products |
|---|---:|---:|---:|
| Base model, zero-shot | 0.6% | 2.0% | 22.0% |
| Base model, 3 examples in the prompt | 16.8% | 11.3% | 10.7% |
| This adapter | 85.8% | 61.3% | 0.0% |
| This adapter + guardrails | **86.2%** | **64.7%** | **0.0%** |

- **Training data is 100% synthetic**, from a rule-based generator: 4,000 orders, labels correct by construction.
- **The external test was written by another LLM and reviewed by hand. It is not made of real customer orders.** The drop
  from 86% to 65% shows how much the model leans on the style of the generator.
- **What still fails:** swapping an off-menu item for a similar one that exists, and changes that apply to only one unit
  ("one of them without pickles"). The guardrails do not catch a wrong product that exists on the menu.
- **Do not** close orders or charge customers without a human confirmation step.

Trained in 110 minutes on one RTX 3060, with the process capped at 8 GB of VRAM.
"""

INGLES_DATASET = """## In English

Informal food-delivery orders in Brazilian Portuguese, each with the restaurant menu and the label as JSON. A rule-based
generator (seed 42) draws the order **structure first** and writes the text second, so labels are never inferred from
text. No LLM wrote or labeled the default configuration.

- **`default`**: 4,000 training, 500 validation and 500 test orders, on 180 menus from 6 store types. Products are split
  60/20/20 between the three sets.
- **`externo`**: 150 test orders on 6 separate menus, written by another LLM and reviewed by hand. They are **not** real
  customer orders.
- **Fields:** `pedido` is the order text, `cardapio` the menu, `rotulo` the label. `nao_encontrados` holds items that are
  not on the menu and vague terms that fit several products.
- **Known gaps:** no half-and-half pizzas, combos, corrections in mid-sentence or references to earlier orders. Hard cases
  are more frequent than in real life: about 25% of the orders ask for something off the menu.
"""


def card_modelo(usuario: str, res: Path, github: str | None = None, space: str | None = None,
                colab: str | None = None) -> str:
    return f"""---
license: apache-2.0
base_model: Qwen/Qwen2.5-1.5B-Instruct
library_name: peft
language:
- pt
pipeline_tag: text-generation
tags:
- lora
- information-extraction
- structured-output
- json
- food-delivery
datasets:
- {usuario}/{REPO_DATASET}
---

# PedidoJSON PT-BR — Qwen2.5-1.5B-Instruct + LoRA

{INGLES_MODELO}
---

## Em português

Adaptador LoRA que transforma **cardápio + pedido em texto livre (pt-BR)** em **JSON validado**: itens, quantidades,
tamanhos, adicionais/remoções, observações e uma lista explícita de itens **não encontrados** no cardápio.

{links(usuario, github, space)}

{demo(usuario, colab)}

## Uso em Python

Requer `transformers`, `peft` e `accelerate`. Roda em GPU ou CPU (em CPU, dezenas de segundos por pedido).

{uso(usuario)}

Decodificação gulosa e `repetition_penalty=1.0`, como na avaliação: o padrão do Qwen (1,05) penaliza as chaves
repetidas do JSON. Em produção, valide a saída contra o cardápio antes de usar: o sistema (d) da avaliação faz validação
Pydantic, move para `nao_encontrados` produtos que não existem e tenta de novo uma vez se o JSON for inválido.

## Dados

[Dataset sintético]({HF}/datasets/{usuario}/{REPO_DATASET}): o gerador cria texto e rótulo juntos (rótulo correto por construção).
Cardápios e a maioria dos produtos do teste não aparecem no treino.

{bloco_dados(Path('data/estatisticas.json'))}

## Treino

{bloco_treino(res)}

## Avaliação (4 sistemas, mesmos dados)

(a) modelo base zero-shot; (b) base few-shot com 3 exemplos; (c) este adaptador; (d) este adaptador + guardrails
(validação Pydantic, checagem de produtos contra o cardápio e uma nova tentativa se a saída for inválida).

{bloco_metricas(res)}

{como_ler(res)}

{limitacoes(res)}"""


CONFIG_EXTERNO = """- config_name: externo
  data_files:
  - split: test
    path: teste_externo.jsonl
"""

SECAO_EXTERNO = """
## Configuração `externo` (só teste)

150 pedidos em 6 cardápios próprios (hamburgueria, pizzaria, açaí, japonês, marmitaria e padaria), **escritos por outro
LLM** e revisados à mão; nunca entraram no treino. Servem para medir o modelo fora do estilo do gerador sintético.
**Não são pedidos reais de clientes.** Na revisão, 9 rótulos de tamanho foram trocados para `null` (produto de tamanho
único que o cliente não especificou), para seguir a regra do schema. Mesmos campos, sem `meta`.
"""


def card_dataset(usuario: str, github: str | None = None, externo: bool = False) -> str:
    texto = _card_dataset(usuario, github)
    texto = texto.replace("__CONFIG_EXTERNO__", CONFIG_EXTERNO if externo else "")
    return texto + (SECAO_EXTERNO if externo else "")


def _card_dataset(usuario: str, github: str | None) -> str:
    schema = f"(schema em [`pedidojson/schema.py`]({github}))" if github else "(schema descrito em **Campos**, abaixo)"
    gerador = f"[`gerar_dados.py`]({github})" if github else "`gerar_dados.py`"
    return f"""---
license: cc-by-4.0
language:
- pt
task_categories:
- text-generation
tags:
- synthetic
- information-extraction
- food-delivery
- json
size_categories:
- 1K<n<10K
configs:
- config_name: default
  data_files:
  - split: train
    path: sintetico_treino.jsonl
  - split: validation
    path: sintetico_validacao.jsonl
  - split: test
    path: sintetico_teste.jsonl
__CONFIG_EXTERNO__---

# PedidoJSON PT-BR — dados sintéticos

{INGLES_DATASET}
---

## Em português

Pedidos de delivery em português informal, cada um com o cardápio do estabelecimento e o rótulo em JSON
{schema}. Usado para treinar [{usuario}/{REPO_MODELO}]({HF}/{usuario}/{REPO_MODELO}).

## Como foi gerado

Um gerador determinístico (seed 42, {gerador}) sorteia primeiro a **estrutura** do pedido (produtos, quantidades,
tamanhos, modificações, itens fora do cardápio) e depois a escreve em texto, com apelidos, gírias, erros de digitação,
números por extenso, emojis e vários formatos de lista. O rótulo nunca é inferido do texto: está correto por construção
e é revalidado (Pydantic + cardápio) antes de ser salvo. Nenhum LLM foi usado para gerar ou rotular.

## Splits

Os produtos de cada categoria são divididos 60/20/20 entre treino/validação/teste; cardápios de validação/teste usam só
produtos do seu split, mais itens comuns (bebidas, batata frita). Nenhum texto de pedido se repete entre splits.

{bloco_dados(Path('data/estatisticas.json'))}

## Campos

- `id`, `cardapio_id`, `cardapio` (`{{id, produtos: [{{nome, tamanhos}}]}}`), `pedido` (texto),
  `meta` (categoria e marcadores: item fora do cardápio, termo ambíguo, tamanho omitido, erro de digitação).
- `rotulo`: `{{"itens": [{{"produto", "quantidade", "tamanho", "adicionar", "remover", "observacao"}}], "nao_encontrados", "observacao_geral"}}`.
  `produto` é sempre um nome exato do cardápio; `quantidade` é inteiro ≥ 1; `tamanho` é um tamanho do produto ou `null`;
  `adicionar`/`remover` são listas de texto em minúsculas; termos fora do cardápio ou ambíguos vão em `nao_encontrados`.

## Vieses e limitações

- Vocabulário e padrões de frase vêm de listas escritas por uma pessoa; a distribuição de casos difíceis é escolhida,
  não observada (ex.: ~25% dos pedidos têm item fora do cardápio, bem acima do esperado na vida real).
- Seis tipos de estabelecimento; produtos e marcas comuns no Brasil (marcas aparecem só como nomes de produto).
- Faltam fenômenos reais: pizza meio a meio, combos, correções ("não, troca por..."), referências a pedidos anteriores.
- Política de rótulo própria: termo genérico que serve para 2+ produtos vai para `nao_encontrados`.
"""




def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--usuario", required=True, help="seu usuário/organização no Hugging Face")
    ap.add_argument("--adaptador", default="outputs/adaptador")
    ap.add_argument("--resultados", default="results")
    ap.add_argument("--saida", default="hf")
    ap.add_argument("--github", help="URL do repositório no GitHub (só entra nos cards se for passada)")
    ap.add_argument("--space", help="URL da demo (só entra no model card se for passada)")
    ap.add_argument("--colab", help="URL 'Abrir no Colab' do notebook (GitHub ou Drive); sem ela, o card manda baixar o .ipynb")
    args = ap.parse_args()
    res = Path(args.resultados)
    out = Path(args.saida)
    if out.exists():
        shutil.rmtree(out)

    m = out / "modelo"
    m.mkdir(parents=True)
    for f in Path(args.adaptador).iterdir():
        if f.is_file() and f.name != "README.md":
            shutil.copy2(f, m / f.name)
    (m / "README.md").write_text(card_modelo(args.usuario, res, args.github, args.space, args.colab), encoding="utf-8")
    shutil.copy2(res / "curvas_loss.png", m / "curvas_loss.png")

    d = out / "dataset"
    d.mkdir(parents=True)
    for f in ("sintetico_treino.jsonl", "sintetico_validacao.jsonl", "sintetico_teste.jsonl", "estatisticas.json"):
        shutil.copy2(Path("data") / f, d / f)
    externo = Path("data/teste_real.jsonl").exists() and tem_teste_real(res)
    if externo:
        cards = {c["id"]: c for c in json.loads(Path("data/teste_real_cardapios.json").read_text(encoding="utf-8"))}
        linhas = []
        for l in Path("data/teste_real.jsonl").read_text(encoding="utf-8").splitlines():
            if not l.strip() or l.lstrip().startswith("//"):
                continue
            e = json.loads(l)
            if e.get("_exemplo"):
                continue
            linhas.append(json.dumps({"id": e["id"], "cardapio_id": e["cardapio_id"], "cardapio": cards[e["cardapio_id"]],
                                      "pedido": e["pedido"], "rotulo": e["rotulo"]}, ensure_ascii=False))
        (d / "teste_externo.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    (d / "README.md").write_text(card_dataset(args.usuario, args.github, externo), encoding="utf-8")

    from importlib.metadata import version
    gradio_versao = version("gradio")
    s = out / "space"
    s.mkdir(parents=True)
    app = Path("app.py").read_text(encoding="utf-8")
    padrao = 'os.environ.get("ADAPTADOR", "outputs/adaptador")'
    assert padrao in app, "app.py mudou: ajuste preparar_hf.py"
    app = app.replace(padrao, f'os.environ.get("ADAPTADOR", "{args.usuario}/{REPO_MODELO}")')
    (s / "app.py").write_text(app, encoding="utf-8")
    shutil.copytree("pedidojson", s / "pedidojson", ignore=shutil.ignore_patterns("__pycache__"))
    (s / "requirements.txt").write_text(
        "--extra-index-url https://download.pytorch.org/whl/cpu\n"  # Space gratuito é só CPU: wheel menor, build mais rápido
        "torch\ntransformers==5.23.0\npeft==0.21.3\npydantic==2.14.3\naccelerate==1.15.0\n", encoding="utf-8"
    )
    (s / "README.md").write_text(f"""---
title: PedidoJSON PT-BR
emoji: 🍔
colorFrom: red
colorTo: yellow
sdk: gradio
sdk_version: {gradio_versao}
app_file: app.py
license: apache-2.0
models:
- Qwen/Qwen2.5-1.5B-Instruct
- {args.usuario}/pedidojson-ptbr-qwen2.5-1.5b-lora
---

Cardápio + pedido em texto livre → JSON validado. Usa o adaptador `{args.usuario}/{REPO_MODELO}`.
Os 3 exemplos são processados ao iniciar o Space e aparecem na hora; o tempo de um pedido novo neste hardware
aparece no topo da página.
""", encoding="utf-8")
    # demo do Colab: código da interface dentro do repo do modelo + notebook (também na raiz, para o GitHub)
    (m / "demo").mkdir()
    shutil.copy2(s / "app.py", m / "demo" / "app.py")
    shutil.copytree(s / "pedidojson", m / "demo" / "pedidojson")
    versoes = {k: version(k) for k in ("transformers", "peft", "accelerate", "gradio", "pydantic")}
    nb = notebook(f"{args.usuario}/{REPO_MODELO}", versoes)
    (m / "demo_colab.ipynb").write_text(nb, encoding="utf-8")
    Path("demo_colab.ipynb").write_text(nb, encoding="utf-8")
    print(json.dumps({"pastas": [str(m), str(d), str(s)], "notebook": "demo_colab.ipynb"}, indent=1))


if __name__ == "__main__":
    main()
