"""Space Gradio: cardápio + pedido -> JSON validado (sistema d: fine-tunado + guardrails).

Variáveis de ambiente:
    MODELO_BASE   (padrão: Qwen/Qwen2.5-1.5B-Instruct)
    ADAPTADOR     caminho local ou repo do Hugging Face com o adaptador LoRA (padrão: outputs/adaptador)

Os 3 exemplos são gerados uma vez quando o app inicia (cache do Gradio) e aparecem na hora para quem visita.
O tempo de cada um é guardado e mostrado no aviso do topo: é a latência medida neste hardware, não uma estimativa.
"""
from __future__ import annotations

import json
import os
import re
import time

import gradio as gr
import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

from pedidojson.guardrails import PEDIDO_VAZIO, mensagem_retentativa, validar_e_corrigir
from pedidojson.prompt import mensagens
from pedidojson.schema import Cardapio, ProdutoCardapio

MODELO_BASE = os.environ.get("MODELO_BASE", "Qwen/Qwen2.5-1.5B-Instruct")
ADAPTADOR = os.environ.get("ADAPTADOR", "outputs/adaptador")

dispositivo = "cuda" if torch.cuda.is_available() else "cpu"
tok = AutoTokenizer.from_pretrained(MODELO_BASE)
if dispositivo == "cpu":
    _dtype = torch.float32
elif torch.cuda.is_bf16_supported(including_emulation=False):
    _dtype = torch.bfloat16  # mesma precisão do treino e da avaliação
else:
    _dtype = torch.float16  # GPUs sem bf16 nativo (ex.: T4 do Colab)
_base = AutoModelForCausalLM.from_pretrained(MODELO_BASE, dtype=_dtype)
modelo = PeftModel.from_pretrained(_base, ADAPTADOR).merge_and_unload().to(dispositivo).eval()
TEMPOS: list[float] = []  # segundos por pedido, medidos nesta execução do app


def ler_cardapio(texto: str) -> Cardapio:
    """Uma linha por produto. Tamanhos opcionais entre parênteses: `Batata Frita (P, M, G)`."""
    produtos = []
    for linha in texto.splitlines():
        linha = linha.strip().lstrip("-•*").strip()
        if not linha:
            continue
        m = re.match(r"^(.*?)\s*\((?:tamanhos?:\s*)?(.*)\)\s*$", linha, re.I)
        if m:
            nome, tams = m.group(1).strip(), [t.strip() for t in re.split(r"[,/;]", m.group(2)) if t.strip()]
        else:
            nome, tams = linha, []
        produtos.append(ProdutoCardapio(nome=nome, tamanhos=tams))
    return Cardapio(id="app", produtos=produtos)


@torch.inference_mode()
def _gerar(msgs: list[dict]) -> str:
    prompt = tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=True)
    enc = tok(prompt, return_tensors="pt", add_special_tokens=False).to(dispositivo)
    out = modelo.generate(**enc, max_new_tokens=512, do_sample=False, temperature=None, top_p=None, top_k=None, repetition_penalty=1.0)
    return tok.decode(out[0, enc["input_ids"].shape[1]:], skip_special_tokens=True)


def extrair(cardapio_txt: str, pedido: str):
    if not cardapio_txt.strip() or not pedido.strip():
        return {}, "Preencha o cardápio e o pedido."
    try:
        card = ler_cardapio(cardapio_txt)
    except Exception as e:  # noqa: BLE001
        return {}, f"Cardápio inválido: {e}"
    t0 = time.perf_counter()
    msgs = mensagens(card, pedido)
    bruto = _gerar(msgs)
    ped, erro, correcoes = validar_e_corrigir(bruto, card)
    notas = []
    if ped is None:
        notas.append(f"1ª saída inválida ({erro}); nova tentativa feita.")
        msgs += [{"role": "assistant", "content": bruto}, {"role": "user", "content": mensagem_retentativa(erro)}]
        ped, erro, correcoes = validar_e_corrigir(_gerar(msgs), card)
        if ped is None:
            notas.append("2ª saída também inválida: devolvendo pedido vazio.")
            ped = PEDIDO_VAZIO
    notas += [f"guardrail: {c}" for c in correcoes]
    seg = time.perf_counter() - t0
    TEMPOS.append(seg)
    notas.append(f"{seg:.1f} s em {dispositivo.upper()}")
    return json.loads(ped.model_dump_json()), "\n".join(notas)


EXEMPLOS = [
    [
        "X-Burguer\nX-Tudo\nBatata Frita (P, M, G)\nCoca-Cola Lata\nCoca-Cola Zero Lata\nGuaraná Lata",
        "manda 2 x burguer sem cebola, uma batata grande e duas coca zero. a do meu filho sem picles",
    ],
    [
        "Pizza Calabresa (Broto, Média, Grande)\nPizza Mussarela (Broto, Média, Grande)\nPizza Portuguesa (Broto, Média, Grande)\n"
        "Esfiha de Carne\nGuaraná Antarctica 2L\nCoca-Cola 2L",
        "boa noite! uma calabresa grande com borda de catupiry, meia dúzia de esfiha de carne e um guaraná de 2 litros. troco pra 100",
    ],
    [
        "Açaí Tradicional (300ml, 500ml, 700ml)\nCupuaçu (300ml, 500ml)\nCreme de Ninho (300ml, 500ml)\nÁgua Mineral 500ml",
        "oi quero 2 açaí de 500 com granola extra e sem banana, um cupuaçu e um suco de laranja 🙏",
    ],
]

_TEMPOS_INICIO: list[float] | None = None


def texto_aviso() -> str:
    """Na 1ª visita, congela os tempos medidos até ali: são os dos exemplos processados ao iniciar o app."""
    global _TEMPOS_INICIO
    if _TEMPOS_INICIO is None and len(TEMPOS) >= len(EXEMPLOS):
        _TEMPOS_INICIO = list(TEMPOS)
    hw = "GPU" if dispositivo == "cuda" else "CPU"
    if not _TEMPOS_INICIO:
        return (
            f"⏳ Rodando em **{hw}**. O app acabou de iniciar e ainda está processando os exemplos: "
            "nos primeiros minutos tudo fica lento. Recarregue a página daqui a pouco."
        )
    return (
        f"⏳ Rodando em **{hw}**. Os exemplos abaixo já estão prontos e aparecem na hora. "
        f"Um pedido novo espera a geração: ao iniciar, neste hardware, cada exemplo levou de "
        f"**{min(_TEMPOS_INICIO):.0f} a {max(_TEMPOS_INICIO):.0f} s**."
    )


with gr.Blocks(title="PedidoJSON PT-BR") as demo:
    gr.Markdown(
        "# PedidoJSON PT-BR\n"
        "Extrai um pedido em texto livre para JSON validado, usando só produtos do cardápio. "
        "Modelo: Qwen2.5-1.5B-Instruct + adaptador LoRA, com guardrails (validação Pydantic, checagem contra o cardápio, "
        "uma nova tentativa se a saída for inválida). Treinado só com dados sintéticos; veja as limitações no model card."
    )
    aviso = gr.Markdown()
    with gr.Row():
        with gr.Column():
            cardapio = gr.Textbox(label="Cardápio (um produto por linha; tamanhos entre parênteses)", lines=10)
            pedido = gr.Textbox(label="Pedido do cliente", lines=3)
            botao = gr.Button("Extrair pedido", variant="primary")
        with gr.Column():
            saida = gr.JSON(label="Pedido estruturado")
            notas = gr.Textbox(label="Notas do pós-processamento", lines=4)
    gr.Examples(
        EXEMPLOS, inputs=[cardapio, pedido], outputs=[saida, notas], fn=extrair,
        cache_examples=True, cache_mode="eager", label="Exemplos (já processados, aparecem na hora)",
    )
    botao.click(extrair, [cardapio, pedido], [saida, notas])
    demo.load(texto_aviso, None, aviso)

if __name__ == "__main__":
    demo.launch()
