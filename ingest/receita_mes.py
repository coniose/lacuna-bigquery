"""Receita estimada do canal num mes (YouTube Analytics, escopo monetario).

Uso:
  python -m ingest.receita_mes 2026-11            # so mostra
  python -m ingest.receita_mes 2026-11 --gravar   # grava no receita.csv do Lacuna Divergente

A 1a execucao abre o navegador para o dono autorizar (token_monetary.json).
"""
import argparse
import calendar
import csv
import sys
from datetime import date
from pathlib import Path

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from lacuna_bq import auth

RECEITA_CSV = Path(r"C:\hd\canais\Lacuna\_identidade\receita.csv")
PISO, TETO = 1100.0, 1300.0


def consultar(mes: str) -> dict:
    ano, m = map(int, mes.split("-"))
    ini = date(ano, m, 1)
    fim = date(ano, m, calendar.monthrange(ano, m)[1])
    yta = build("youtubeAnalytics", "v2", credentials=auth.revenue_credentials(), cache_discovery=False)
    r = yta.reports().query(
        ids="channel==MINE", startDate=ini.isoformat(), endDate=fim.isoformat(),
        metrics="estimatedRevenue,estimatedAdRevenue,grossRevenue", currency="BRL",
    ).execute()
    cab = [h["name"] for h in r.get("columnHeaders", [])]
    linha = (r.get("rows") or [[0] * len(cab)])[0]
    return dict(zip(cab, linha))


def gravar(mes: str, adsense: float) -> None:
    linhas = list(csv.DictReader(RECEITA_CSV.open(encoding="utf-8")))
    campos = ["mes", "adsense", "afiliados", "outros", "total", "media_3m", "termostato", "informado_em", "obs"]
    reg = next((l for l in linhas if l["mes"] == mes), None)
    if reg is None:
        reg = {c: "" for c in campos}
        reg["mes"] = mes
        linhas.append(reg)
    reg["adsense"] = f"{adsense:.2f}"
    tot = sum(float(reg[c] or 0) for c in ("adsense", "afiliados", "outros"))
    reg["total"] = f"{tot:.2f}"
    reg["informado_em"] = date.today().isoformat()
    reg["obs"] = (reg["obs"] + "; " if reg["obs"] else "") + "adsense pela API (estimatedRevenue, BRL)"
    linhas.sort(key=lambda l: l["mes"])
    # termostato: media de 3 meses; liga com 2 meses seguidos abaixo do piso; desliga acima do teto; partida ligado
    estado = "ligado"
    abaixo = 0
    for i, l in enumerate(linhas):
        janela = [float(x["total"] or 0) for x in linhas[max(0, i - 2): i + 1]]
        media = sum(janela) / len(janela)
        l["media_3m"] = f"{media:.2f}"
        abaixo = abaixo + 1 if media < PISO else 0
        if len(janela) == 3 and media > TETO:
            estado = "desligado"
        elif abaixo >= 2:
            estado = "ligado"
        l["termostato"] = estado
    with RECEITA_CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(linhas)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("mes")
    ap.add_argument("--gravar", action="store_true")
    a = ap.parse_args()
    try:
        d = consultar(a.mes)
    except HttpError as e:
        sys.exit(f"API recusou: {e.status_code} {e.reason}")
    print(a.mes, d)
    if a.gravar:
        gravar(a.mes, float(d.get("estimatedRevenue", 0) or 0))
        print("gravado em", RECEITA_CSV)


if __name__ == "__main__":
    main()
