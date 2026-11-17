"""Avaliação dos 4 sistemas nos mesmos dados.

  (a) base_zero_shot   modelo base, prompt + schema
  (b) base_few_shot    modelo base, 3 exemplos do treino no prompt
  (c) finetunado       modelo base + adaptador LoRA
  (d) finetunado_guard (c) + guardrails (Pydantic, produtos x cardápio, 1 nova tentativa se inválido)

Uso:
    python avaliar.py --adaptador outputs/adaptador
    python avaliar.py --adaptador outputs/mvp --limite-sintetico 100 --saida results/mvp

Todos os números de results/metricas.md saem daqui; nada é escrito à mão.
"""
from __future__ import annotations

import argparse
import json
import platform
import statistics
import time
from datetime import datetime
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, set_seed

from pedidojson.dados import carregar_exemplos
from pedidojson.guardrails import PEDIDO_VAZIO, mensagem_retentativa, validar_e_corrigir
from pedidojson.metricas import agregar, tipos_de_erro
from pedidojson.prompt import mensagens
from pedidojson.schema import Pedido, parse_saida, pedido_para_json

SISTEMAS = {
    "a": "(a) base zero-shot",
    "b": "(b) base few-shot (3 ex.)",
    "c": "(c) fine-tunado (LoRA)",
    "d": "(d) fine-tunado + guardrails",
}


# ===================================================================== few-shot
def escolher_few_shot(treino: list[dict]) -> list[tuple]:
    """3 exemplos fixos do treino, de categorias diferentes, cobrindo: tamanho+modificação,
    item fora do cardápio e pedido com vários itens."""
    criterios = [
        lambda e: any(i.tamanho for i in e["rotulo"].itens) and any(i.remover or i.adicionar for i in e["rotulo"].itens),
        lambda e: len(e["rotulo"].nao_encontrados) >= 1 and len(e["rotulo"].itens) >= 1,
        lambda e: len(e["rotulo"].itens) >= 3 and e["rotulo"].observacao_geral is not None,
    ]
    escolhidos, cats = [], set()
    for crit in criterios:
        for e in treino:
            cat = e["meta"].get("categoria")
            if cat not in cats and crit(e) and len(e["cardapio"].produtos) <= 14:
                escolhidos.append(e)
                cats.add(cat)
                break
    return [(e["cardapio"], e["pedido"], e["rotulo"]) for e in escolhidos]


# ===================================================================== geração
class Gerador:
    def __init__(self, modelo, tok, max_new_tokens: int):
        self.modelo, self.tok, self.max_new = modelo, tok, max_new_tokens

    @torch.inference_mode()
    def gerar(self, lista_msgs: list[list[dict]], batch: int) -> list[str]:
        prompts = [self.tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True) for m in lista_msgs]
        ordem = sorted(range(len(prompts)), key=lambda i: -len(prompts[i]))
        saidas = [None] * len(prompts)
        dev = self.modelo.device
        for s in range(0, len(ordem), batch):
            idx = ordem[s : s + batch]
            enc = self.tok([prompts[i] for i in idx], return_tensors="pt", padding=True, add_special_tokens=False).to(dev)
            out = self.modelo.generate(
                **enc, max_new_tokens=self.max_new, do_sample=False, temperature=None, top_p=None, top_k=None, repetition_penalty=1.0,
                pad_token_id=self.tok.pad_token_id,
            )
            novos = out[:, enc["input_ids"].shape[1]:]
            for k, i in enumerate(idx):
                saidas[i] = self.tok.decode(novos[k], skip_special_tokens=True)
            print(f"  {min(s + batch, len(ordem))}/{len(ordem)}", end="\r", flush=True)
        print()
        return saidas


def aplicar_guardrails(ger: Gerador, exemplos: list[dict], brutos_c: list[str], batch: int) -> list[dict]:
    """Recebe as saídas do sistema (c) e aplica pós-processamento; refaz só as inválidas."""
    res = []
    retentar = []
    for k, (ex, txt) in enumerate(zip(exemplos, brutos_c)):
        ped, erro, corr = validar_e_corrigir(txt, ex["cardapio"])
        res.append({"texto": txt, "pedido": ped, "correcoes": corr, "retentativa": False, "fallback": False})
        if ped is None:
            retentar.append((k, erro))
    if retentar:
        msgs = []
        for k, erro in retentar:
            m = mensagens(exemplos[k]["cardapio"], exemplos[k]["pedido"])
            m += [{"role": "assistant", "content": brutos_c[k]}, {"role": "user", "content": mensagem_retentativa(erro)}]
            msgs.append(m)
        novos = ger.gerar(msgs, batch)
        for (k, _), txt in zip(retentar, novos):
            ped, erro, corr = validar_e_corrigir(txt, exemplos[k]["cardapio"])
            res[k].update(texto=txt, retentativa=True, correcoes=corr)
            if ped is None:
                ped = PEDIDO_VAZIO
                res[k]["fallback"] = True
            res[k]["pedido"] = ped
    return res


def pipeline_d_um(ger: Gerador, ex: dict) -> Pedido:
    """Versão de um pedido só, usada para medir latência do sistema (d) ponta a ponta."""
    m = mensagens(ex["cardapio"], ex["pedido"])
    txt = ger.gerar([m], 1)[0]
    ped, erro, _ = validar_e_corrigir(txt, ex["cardapio"])
    if ped is None:
        m += [{"role": "assistant", "content": txt}, {"role": "user", "content": mensagem_retentativa(erro)}]
        ped, _, _ = validar_e_corrigir(ger.gerar([m], 1)[0], ex["cardapio"])
    return ped or PEDIDO_VAZIO


# ===================================================================== latência
def medir_latencia(ger: Gerador, exemplos: list[dict], sistema: str, few: list) -> dict:
    tempos = []
    # aquecimento
    ger.gerar([mensagens(exemplos[0]["cardapio"], exemplos[0]["pedido"])], 1)
    for ex in exemplos:
        if ger.modelo.device.type == "cuda":
            torch.cuda.synchronize()
        t0 = time.perf_counter()
        if sistema == "d":
            pipeline_d_um(ger, ex)
        else:
            m = mensagens(ex["cardapio"], ex["pedido"], few if sistema == "b" else None)
            ger.gerar([m], 1)
        if ger.modelo.device.type == "cuda":
            torch.cuda.synchronize()
        tempos.append(time.perf_counter() - t0)
    tempos.sort()
    p95 = tempos[min(len(tempos) - 1, int(round(0.95 * (len(tempos) - 1))))]
    return {"n": len(tempos), "media_s": statistics.mean(tempos), "p95_s": p95}


# ===================================================================== relatório
def _pct(x):
    return "—" if x != x else f"{100 * x:.1f}%"


def _lat(d):
    return "—" if not d else f"{d['media_s']:.2f} / {d['p95_s']:.2f}"


def escrever_metricas_md(caminho: Path, todas: dict, lat: dict, info: dict) -> None:
    linhas = [
        "# Métricas — PedidoJSON PT-BR",
        "",
        f"Gerado automaticamente por `avaliar.py` em {info['data']}. Não edite à mão.",
        "",
        f"- Modelo base: `{info['modelo_base']}`; adaptador: `{info['adaptador']}` ({info['tamanho_adaptador_mb']} MB)",
        f"- Hardware: GPU {info['gpu']}; CPU {info['cpu']} ({info['threads_cpu']} threads)",
        f"- Decodificação gulosa (greedy), repetition_penalty=1.0, max_new_tokens={info['max_new_tokens']}",
        "",
    ]
    for conjunto, met in todas.items():
        n = next(iter(met.values()))["n"]
        linhas += [
            f"## {conjunto} (n = {n})",
            "",
            "| Sistema | JSON válido | Schema ok | Acerto exato | Item P | Item R | Item F1 | Produto alucinado | Recall não-encontrados |",
            "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
        for s, m in met.items():
            linhas.append(
                f"| {SISTEMAS[s]} | {_pct(m['json_valido'])} | {_pct(m['schema_ok'])} | **{_pct(m['acerto_exato'])}** | "
                f"{_pct(m['item_precisao'])} | {_pct(m['item_recall'])} | {_pct(m['item_f1'])} | "
                f"{_pct(m['alucinacao'])} | {_pct(m['nao_enc_recall'])} |"
            )
        extras = [f"{SISTEMAS[s]}: retentativas {_pct(m['retentativas'])}, fallback vazio {_pct(m['fallback'])}"
                  for s, m in met.items() if "retentativas" in m]
        if extras:
            linhas += ["", "Guardrails: " + "; ".join(extras) + "."]
        linhas += [
            "",
            f"Itens no ouro: {met[next(iter(met))].get('itens_ouro', '—')}; "
            f"termos em `nao_encontrados` no ouro: {met[next(iter(met))]['nao_enc_total_ouro']}.",
            "",
        ]
    linhas += [
        "## Latência por pedido (segundos, média / p95, batch = 1)",
        "",
        "| Sistema | GPU | CPU |",
        "|---|---:|---:|",
    ]
    for s in SISTEMAS:
        if s in lat.get("gpu", {}) or s in lat.get("cpu", {}):
            linhas.append(f"| {SISTEMAS[s]} | {_lat(lat.get('gpu', {}).get(s))} | {_lat(lat.get('cpu', {}).get(s))} |")
    ng = next(iter(lat.get("gpu", {}).values()), {}).get("n", 0)
    nc = next(iter(lat.get("cpu", {}).values()), {}).get("n", 0)
    linhas += [
        "",
        f"Latência medida nos primeiros {ng} pedidos do teste sintético (GPU) e {nc} (CPU), um de cada vez, "
        "incluindo tokenização e (no sistema d) pós-processamento e eventual nova tentativa. "
        "Em (c)/(d) o adaptador LoRA foi fundido ao modelo (merge) antes de medir.",
        "",
        "Definições das métricas: ver `pedidojson/metricas.py` e a seção Avaliação do README.",
    ]
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


def escrever_erros_md(caminho: Path, nome_sistema: str, conjunto: str, erros: list[dict], total_erros: int, n: int) -> None:
    grupos: dict[str, list[dict]] = {}
    for e in erros:
        grupos.setdefault(e["tipos"][0], []).append(e)
    linhas = [
        f"# Erros reais — {nome_sistema}",
        "",
        f"Conjunto: {conjunto}. {total_erros} de {n} pedidos não tiveram acerto exato; abaixo, {len(erros)} deles, "
        "escolhidos de forma determinística (rodízio entre os tipos de erro, na ordem do arquivo). "
        "Gerado automaticamente por `avaliar.py`.",
        "",
        "Contagem de tipos entre TODOS os erros deste conjunto:",
        "",
    ]
    contagem: dict[str, int] = {}
    for e in erros_todos_cache:
        for t in e["tipos"]:
            contagem[t] = contagem.get(t, 0) + 1
    for t, c in sorted(contagem.items(), key=lambda x: -x[1]):
        linhas.append(f"- {t}: {c}")
    linhas.append("")
    for tipo, lst in grupos.items():
        linhas += [f"## {tipo}", ""]
        for e in lst:
            linhas += [
                f"### `{e['id']}` — tipos: {', '.join(e['tipos'])}",
                "",
                "Cardápio: " + "; ".join(e["cardapio"]),
                "",
                f"Pedido: `{e['pedido']}`",
                "",
                f"- Esperado: `{e['ouro']}`",
                f"- Previsto: `{e['previsto']}`",
                "",
            ]
    caminho.write_text("\n".join(linhas) + "\n", encoding="utf-8")


erros_todos_cache: list[dict] = []


def selecionar_erros(lst: list[dict], k: int) -> list[dict]:
    por_tipo: dict[str, list[dict]] = {}
    for e in lst:
        por_tipo.setdefault(e["tipos"][0], []).append(e)
    escolhidos = []
    while len(escolhidos) < k and any(por_tipo.values()):
        for t in sorted(por_tipo):
            if por_tipo[t] and len(escolhidos) < k:
                escolhidos.append(por_tipo[t].pop(0))
    return escolhidos


# ===================================================================== main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--modelo", default="Qwen/Qwen2.5-1.5B-Instruct")
    ap.add_argument("--adaptador", default="outputs/adaptador")
    ap.add_argument("--treino", default="data/sintetico_treino.jsonl")
    ap.add_argument("--teste-sintetico", default="data/sintetico_teste.jsonl")
    ap.add_argument("--teste-real", default="data/teste_real.jsonl")
    ap.add_argument("--cardapios-real", default="data/teste_real_cardapios.json")
    ap.add_argument("--limite-sintetico", type=int, default=None)
    ap.add_argument("--sistemas", default="abcd")
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--max-new-tokens", type=int, default=512)
    ap.add_argument("--latencia-gpu", type=int, default=50, help="nº de pedidos para medir latência em GPU (0 = pula)")
    ap.add_argument("--latencia-cpu", type=int, default=10, help="nº de pedidos para medir latência em CPU (0 = pula)")
    ap.add_argument("--saida", default="results")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    set_seed(args.seed)
    saida = Path(args.saida)
    (saida / "predicoes").mkdir(parents=True, exist_ok=True)

    conjuntos = {}
    sint = carregar_exemplos(args.teste_sintetico)
    if args.limite_sintetico:
        sint = sint[: args.limite_sintetico]
    conjuntos["Teste sintético (cardápios não vistos no treino)"] = ("sintetico", sint)
    if Path(args.teste_real).exists():
        real = carregar_exemplos(args.teste_real, args.cardapios_real)
        if real:
            conjuntos["Teste externo (pedidos gerados por outro LLM, revisados à mão)"] = ("externo", real)
    few = escolher_few_shot(carregar_exemplos(args.treino)[:2000])
    (saida / "few_shot_ids.json").write_text(json.dumps([pedido_para_json(r) for _, _, r in few], ensure_ascii=False, indent=1), encoding="utf-8")

    cuda = torch.cuda.is_available()
    dtype = torch.bfloat16 if cuda and torch.cuda.is_bf16_supported() else (torch.float16 if cuda else torch.float32)
    tok = AutoTokenizer.from_pretrained(args.modelo)
    tok.padding_side = "left"
    base = AutoModelForCausalLM.from_pretrained(args.modelo, dtype=dtype, attn_implementation="sdpa").to("cuda" if cuda else "cpu")
    base.eval()
    precisa_adaptador = any(s in args.sistemas for s in "cd")
    modelo = PeftModel.from_pretrained(base, args.adaptador) if precisa_adaptador else base
    modelo.eval()
    ger = Gerador(modelo, tok, args.max_new_tokens)

    todas: dict[str, dict] = {}
    erros_por_conj: dict[str, dict[str, list]] = {}
    for nome_conj, (tag, exs) in conjuntos.items():
        print(f"== {nome_conj}: {len(exs)} pedidos")
        met_conj = {}
        brutos: dict[str, list[str]] = {}
        for s in "abc":
            if s not in args.sistemas and not (s == "c" and "d" in args.sistemas):
                continue
            print(f"-- sistema {s}")
            msgs = [mensagens(e["cardapio"], e["pedido"], few if s == "b" else None) for e in exs]
            if s in "ab" and precisa_adaptador:
                with modelo.disable_adapter():
                    brutos[s] = ger.gerar(msgs, args.batch if s == "a" else max(1, args.batch // 2))
            else:
                brutos[s] = ger.gerar(msgs, args.batch)
        resultados_por_sistema: dict[str, list[dict]] = {}
        for s in brutos:
            rs = []
            for e, txt in zip(exs, brutos[s]):
                obj, ped = parse_saida(txt)
                rs.append({"json_ok": obj is not None, "pred": ped, "ouro": e["rotulo"], "cardapio": e["cardapio"], "texto": txt})
            resultados_por_sistema[s] = rs
        if "d" in args.sistemas:
            print("-- sistema d (guardrails)")
            gd = aplicar_guardrails(ger, exs, brutos["c"], args.batch)
            resultados_por_sistema["d"] = [
                {"json_ok": True, "pred": g["pedido"], "ouro": e["rotulo"], "cardapio": e["cardapio"], "texto": g["texto"],
                 "retentativa": g["retentativa"], "fallback": g["fallback"], "correcoes": g["correcoes"]}
                for e, g in zip(exs, gd)
            ]
        for s in [x for x in "abcd" if x in resultados_por_sistema and x in args.sistemas]:
            rs = resultados_por_sistema[s]
            m = agregar(rs)
            m["itens_ouro"] = sum(len(e["rotulo"].itens) for e in exs)
            if s == "d":
                m["retentativas"] = sum(r["retentativa"] for r in rs) / len(rs)
                m["fallback"] = sum(r["fallback"] for r in rs) / len(rs)
            met_conj[s] = m
            with (saida / "predicoes" / f"{tag}_{s}.jsonl").open("w", encoding="utf-8") as f:
                for e, r in zip(exs, rs):
                    f.write(json.dumps({
                        "id": e["id"], "pedido": e["pedido"], "saida_bruta": r["texto"],
                        "previsto": r["pred"].model_dump() if r["pred"] else None,
                        "ouro": e["rotulo"].model_dump(),
                        "tipos_erro": None if r["pred"] and _exato(r) else tipos_de_erro(r["pred"], e["rotulo"], e["cardapio"], r["json_ok"]),
                        **({"correcoes": r["correcoes"], "retentativa": r["retentativa"]} if s == "d" else {}),
                    }, ensure_ascii=False) + "\n")
            erros_por_conj.setdefault(tag, {})[s] = [
                {"id": e["id"], "pedido": e["pedido"], "cardapio": e["cardapio"].nomes(),
                 "ouro": pedido_para_json(e["rotulo"]), "previsto": pedido_para_json(r["pred"]) if r["pred"] else r["texto"][:400],
                 "tipos": tipos_de_erro(r["pred"], e["rotulo"], e["cardapio"], r["json_ok"])}
                for e, r in zip(exs, rs) if not _exato(r)
            ]
            print(f"   {SISTEMAS[s]}: exato={m['acerto_exato']:.3f} F1={m['item_f1']:.3f} json={m['json_valido']:.3f} schema={m['schema_ok']:.3f} aluc={m['alucinacao']:.3f}")
        todas[nome_conj] = met_conj

    # ---------------------------------------------------------------- latência
    lat: dict[str, dict] = {"gpu": {}, "cpu": {}}
    exs_lat = conjuntos[next(iter(conjuntos))][1]

    tam_adapt = sum(f.stat().st_size for f in Path(args.adaptador).glob("adapter_model.*")) / 1024**2 if precisa_adaptador else 0
    # (a)/(b) primeiro, com o adaptador desligado; depois o merge para (c)/(d)
    if cuda and args.latencia_gpu > 0:
        for s in [x for x in "ab" if x in args.sistemas]:
            print(f"-- latência gpu sistema {s}")
            if precisa_adaptador:
                with modelo.disable_adapter():
                    lat["gpu"][s] = medir_latencia(ger, exs_lat[: args.latencia_gpu], s, few)
            else:
                lat["gpu"][s] = medir_latencia(ger, exs_lat[: args.latencia_gpu], s, few)
    fundido = modelo.merge_and_unload() if precisa_adaptador else None
    if cuda and args.latencia_gpu > 0 and fundido is not None:
        for s in [x for x in "cd" if x in args.sistemas]:
            print(f"-- latência gpu sistema {s}")
            lat["gpu"][s] = medir_latencia(Gerador(fundido, tok, args.max_new_tokens), exs_lat[: args.latencia_gpu], s, few)
    if args.latencia_cpu > 0:
        del fundido, modelo, base
        if cuda:
            torch.cuda.empty_cache()
        base_cpu = AutoModelForCausalLM.from_pretrained(args.modelo, dtype=torch.float32, attn_implementation="sdpa").eval()
        for s in [x for x in "ab" if x in args.sistemas]:
            print(f"-- latência cpu sistema {s}")
            lat["cpu"][s] = medir_latencia(Gerador(base_cpu, tok, args.max_new_tokens), exs_lat[: args.latencia_cpu], s, few)
        if precisa_adaptador:
            ft_cpu = PeftModel.from_pretrained(base_cpu, args.adaptador).merge_and_unload().eval()
            for s in [x for x in "cd" if x in args.sistemas]:
                print(f"-- latência cpu sistema {s}")
                lat["cpu"][s] = medir_latencia(Gerador(ft_cpu, tok, args.max_new_tokens), exs_lat[: args.latencia_cpu], s, few)

    info = {
        "data": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "modelo_base": args.modelo,
        "adaptador": args.adaptador,
        "tamanho_adaptador_mb": round(tam_adapt, 1),
        "gpu": torch.cuda.get_device_name(0) if cuda else "—",
        "cpu": platform.processor() or platform.machine(),
        "threads_cpu": torch.get_num_threads(),
        "max_new_tokens": args.max_new_tokens,
        "few_shot": "3 exemplos fixos do treino (ver few_shot_ids.json)",
    }
    (saida / "metricas.json").write_text(json.dumps({"info": info, "metricas": todas, "latencia": lat}, ensure_ascii=False, indent=2), encoding="utf-8")
    escrever_metricas_md(saida / "metricas.md", todas, lat, info)

    # ---------------------------------------------------------------- erros do melhor sistema
    conj_tag = "externo" if "externo" in erros_por_conj else "sintetico"
    conj_nome = [k for k, v in conjuntos.items() if v[0] == conj_tag][0]
    melhor = max(todas[conj_nome], key=lambda s: (todas[conj_nome][s]["acerto_exato"], todas[conj_nome][s]["item_f1"]))
    lst = erros_por_conj[conj_tag][melhor]
    erros_todos_cache.clear()
    erros_todos_cache.extend(lst)
    escrever_erros_md(saida / "erros.md", SISTEMAS[melhor], conj_nome, selecionar_erros(list(lst), 15), len(lst), len(conjuntos[conj_nome][1]))
    print((saida / "metricas.md").read_text(encoding="utf-8"))


def _exato(r: dict) -> bool:
    from pedidojson.metricas import acerto_exato
    return acerto_exato(r["pred"], r["ouro"])


if __name__ == "__main__":
    main()
