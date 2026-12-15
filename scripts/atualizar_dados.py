#!/usr/bin/env python3
"""Atualiza o dados.json do Painel de prazos e processos.

Uso:
    python3 scripts/atualizar_dados.py ATUAL.json NOVOS.json SAIDA.json [--hoje AAAA-MM-DD]

NOVOS.json = {"pubs": [...], "jus": [...]} extraídos dos e-mails do Aviso Urgente
(publicações/intimações) e do Jusbrasil (alertas), no mesmo formato dos itens de
ATUAL.json. Campos mínimos:
  pubs: data_disponibilizacao, tribunal, orgao, processo, partes, tipo, resumo,
        prazo_dias (int|null), audiencia ("AAAA-MM-DD HH:MM"|null), urgente (bool)
  jus:  data, tipo, processo, tribunal, partes, resumo, assunto_email
  andamentos (e-mails "Novos andamentos" do Control JUS):
        processo, tribunal, partes, orgao, assuntos, data, texto

O script:
  * deduplica (processo + data + tipo + início do resumo);
  * calcula o vencimento ("vence"; e "vence_sug" para os possíveis prazos em
    "sug") apenas onde ainda não existe, sem reescrever datas já fixadas
    (use --recalcular para forçar), e relata divergências; regras:
    publicação = 1º dia útil após a disponibilização no DJEN (art. 224, §2º, CPC;
    art. 4º, §3º, Lei 11.419/2006); início = 1º dia útil após a publicação
    (art. 224, §3º, CPC; art. 775 CLT); exclui sábados, domingos, feriados
    nacionais, dias do art. 62 da Lei 5.010/1966 (só Justiça do Trabalho/Federal),
    Carnaval e Corpus Christi, e suspende de 20/12 a 20/01 (art. 775-A CLT;
    art. 220 CPC). Prazo em dobro não é aplicado automaticamente;
  * reconstrói a lista de processos (eventos, fontes, última movimentação) e o
    histograma semanal.
Feriados locais e suspensões por portaria não entram: conferir sempre no PJe.
"""
import json
import sys
from datetime import date, timedelta


def pascoa(ano):
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = ((h + l - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


_cache = {}


def feriados(ano, federal):
    chave = (ano, federal)
    if chave in _cache:
        return _cache[chave]
    fixos = ["01-01", "04-21", "05-01", "09-07", "10-12", "11-02", "11-15", "11-20", "12-25"]
    if federal:  # Lei 5.010/1966, art. 62, IV
        fixos += ["08-11", "11-01", "12-08"]
    s = {date.fromisoformat(f"{ano}-{x}") for x in fixos}
    p = pascoa(ano)
    s |= {p - timedelta(days=48), p - timedelta(days=47)}  # Carnaval (seg/ter)
    s.add(p - timedelta(days=2))  # Sexta-feira da Paixão
    if federal:  # Semana Santa: quarta e quinta (Lei 5.010/1966, art. 62, II)
        s |= {p - timedelta(days=4), p - timedelta(days=3)}
    s.add(p + timedelta(days=60))  # Corpus Christi
    _cache[chave] = s
    return s


def recesso(d):
    return (d.month == 12 and d.day >= 20) or (d.month == 1 and d.day <= 20)


def util(d, federal):
    return d.weekday() < 5 and d not in feriados(d.year, federal) and not recesso(d)


def proximo_util(d, federal):
    d += timedelta(days=1)
    while not util(d, federal):
        d += timedelta(days=1)
    return d


def eh_federal(tribunal):
    t = (tribunal or "").upper()
    return t.startswith(("TRT", "TRF", "TST"))


def calcula_vencimento(disponibilizacao, dias, tribunal):
    fed = eh_federal(tribunal)
    publicacao = proximo_util(date.fromisoformat(disponibilizacao), fed)
    d = publicacao
    for _ in range(int(dias)):
        d = proximo_util(d, fed)
    return publicacao.isoformat(), d.isoformat()


def chave_pub(p):
    return (p.get("processo"), p.get("data_disponibilizacao") or p.get("data_envio"),
            p.get("tipo"), (p.get("resumo") or "")[:60])


def chave_jus(j):
    return (j.get("processo"), j.get("data"), j.get("tipo"), (j.get("resumo") or "")[:60])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    hoje = date.today().isoformat()
    if "--hoje" in sys.argv:
        hoje = sys.argv[sys.argv.index("--hoje") + 1]
        args.remove(hoje)
    atual_f, novos_f, saida_f = args
    D = json.load(open(atual_f, encoding="utf-8"))
    N = json.load(open(novos_f, encoding="utf-8"))

    vistos = {chave_pub(p) for p in D["pubs"]}
    add_p = 0
    for p in N.get("pubs", []):
        p.setdefault("data_envio", p.get("data_disponibilizacao"))
        p.setdefault("data_publicacao", None)
        if chave_pub(p) not in vistos:
            D["pubs"].append(p)
            vistos.add(chave_pub(p))
            add_p += 1
    vistos = {chave_jus(j) for j in D["jus"]}
    add_j = 0
    for j in N.get("jus", []):
        if chave_jus(j) not in vistos:
            D["jus"].append(j)
            vistos.add(chave_jus(j))
            add_j += 1

    add_a = 0
    meta0 = {p["processo"]: p for p in D["proc"]}
    for a in N.get("andamentos", []):
        m = meta0.get(a["processo"])
        if not m:
            m = {"processo": a["processo"], "tribunal": a.get("tribunal"), "partes": a.get("partes"),
                 "orgao": a.get("orgao", ""), "assuntos": a.get("assuntos", ""), "fase": "",
                 "fontes": [], "eventos": []}
            D["proc"].append(m)
            meta0[a["processo"]] = m
        for campo in ("orgao", "assuntos"):
            if a.get(campo) and not m.get(campo):
                m[campo] = a[campo]
        if "Aviso Urgente" not in m["fontes"]:
            m["fontes"].append("Aviso Urgente")
        ev = {"data": a["data"], "fonte": "Andamento", "texto": a["texto"]}
        if not any(e["data"] == ev["data"] and e["texto"] == ev["texto"] for e in m.setdefault("eventos", [])):
            m["eventos"].append(ev)
            add_a += 1

    # Vencimentos: só calcula onde ainda não há data (não reescreve o que já foi
    # fixado/conferido), salvo com --recalcular. Divergências são apenas relatadas.
    recalc = "--recalcular" in sys.argv
    alterados = []
    for p in D["pubs"]:
        base = p.get("data_disponibilizacao") or p.get("data_envio")
        if not base:
            continue
        if p.get("prazo_dias"):
            pub, venc = calcula_vencimento(base, p["prazo_dias"], p.get("tribunal"))
            p.setdefault("data_publicacao", pub)
            if not p.get("vence") or recalc:
                p["vence"] = venc
            elif p["vence"] != venc:
                alterados.append((p["processo"], p["vence"], venc))
        sug = p.get("sug")
        if isinstance(sug, dict) and sug.get("dias") and (not p.get("vence_sug") or recalc):
            p["vence_sug"] = calcula_vencimento(base, sug["dias"], p.get("tribunal"))[1]

    # Processos: preserva metadados existentes e reconstrói eventos.
    meta = {p["processo"]: p for p in D["proc"]}
    eventos = {}
    for p in D["pubs"]:
        eventos.setdefault(p["processo"], []).append(
            {"data": p.get("data_disponibilizacao") or p.get("data_envio"), "fonte": "Publicação",
             "texto": f'{p.get("tipo")}: {p.get("resumo")}'}, )
        m = meta.setdefault(p["processo"], {"processo": p["processo"], "tribunal": p.get("tribunal"),
                                            "partes": p.get("partes"), "orgao": p.get("orgao"),
                                            "assuntos": "", "fase": "", "fontes": []})
        if "Publicação" not in m["fontes"]:
            m["fontes"].append("Publicação")
    for j in D["jus"]:
        if not j.get("processo"):
            continue
        eventos.setdefault(j["processo"], []).append(
            {"data": j["data"], "fonte": "Jusbrasil", "texto": f'{j.get("tipo")}: {j.get("resumo")}'})
        m = meta.setdefault(j["processo"], {"processo": j["processo"], "tribunal": j.get("tribunal"),
                                            "partes": j.get("partes"), "orgao": "", "assuntos": "",
                                            "fase": "", "fontes": []})
        if "Jusbrasil" not in m["fontes"]:
            m["fontes"].append("Jusbrasil")
    for num, m in meta.items():
        antigos = [e for e in m.get("eventos", []) if e.get("fonte") not in ("Publicação", "Jusbrasil")]
        ev, vistos_ev = [], set()
        for e in eventos.get(num, []) + antigos:
            k = (e["data"], e["fonte"], e["texto"][:80])
            if k not in vistos_ev:
                vistos_ev.add(k)
                ev.append(e)
        ev.sort(key=lambda e: e["data"] or "", reverse=True)
        m["eventos"] = ev
        m["ultimo"] = ev[0]["data"] if ev else m.get("ultimo")
    D["proc"] = sorted(meta.values(), key=lambda m: m.get("ultimo") or "", reverse=True)

    # Histograma semanal (últimas 9 semanas, segunda-feira como início).
    h = date.fromisoformat(hoje)
    seg = h - timedelta(days=h.weekday())
    semanas = []
    for i in range(8, -1, -1):
        ini = seg - timedelta(weeks=i)
        fim = ini + timedelta(days=6)
        n = sum(1 for p in D["pubs"]
                if ini.isoformat() <= (p.get("data_disponibilizacao") or p.get("data_envio") or "") <= fim.isoformat())
        semanas.append({"ini": ini.isoformat(), "n": n})
    D["semanas"] = semanas
    D["hoje"] = hoje

    json.dump(D, open(saida_f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({"novas_publicacoes": add_p, "novos_alertas_jusbrasil": add_j, "novos_andamentos": add_a,
                      "total_publicacoes": len(D["pubs"]), "total_processos": len(D["proc"]),
                      "vencimentos_divergentes_mantidos": alterados}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
