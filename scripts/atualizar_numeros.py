"""Atualiza os números do perfil (README.md e assets/terminal.svg).

Cada número fica entre marcadores, por exemplo:
    <!--n:visitas:curto-->30 mi+<!--/n-->
O script busca o valor atual e troca só o texto entre os marcadores.
Se uma fonte falhar, o número antigo fica como está.

Fontes:
    visitas -> API pública do Roblox (Anime Evolution Simulator)
    membros -> API pública do Roblox (Anime Mix Studios)
    views   -> YouTube Data API (precisa da variável YOUTUBE_API_KEY)
    anos    -> ano atual menos o ano em que comecei
"""

import datetime
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVOS = [RAIZ / "README.md", RAIZ / "assets" / "terminal.svg"]

ANO_INICIO = 2017
PLACE_ANIME_EVOLUTION = 10723695195
GRUPO_ANIME_MIX = 15746664
CANAL_YOUTUBE = "sincedev"

MARCADOR = re.compile(r"(<!--n:(\w+):(\w+)-->)(.*?)(<!--/n-->)")


def buscar_json(url):
    pedido = urllib.request.Request(url, headers={"User-Agent": "sincevoid-readme"})
    with urllib.request.urlopen(pedido, timeout=20) as resposta:
        return json.load(resposta)


def visitas_roblox():
    universo = buscar_json(
        f"https://apis.roblox.com/universes/v1/places/{PLACE_ANIME_EVOLUTION}/universe"
    )["universeId"]
    jogo = buscar_json(f"https://games.roblox.com/v1/games?universeIds={universo}")
    return jogo["data"][0]["visits"]


def membros_roblox():
    return buscar_json(f"https://groups.roblox.com/v1/groups/{GRUPO_ANIME_MIX}")["memberCount"]


def views_youtube():
    chave = os.environ.get("YOUTUBE_API_KEY")
    if not chave:
        raise RuntimeError("YOUTUBE_API_KEY não definida")
    dados = buscar_json(
        "https://www.googleapis.com/youtube/v3/channels"
        f"?part=statistics&forHandle={CANAL_YOUTUBE}&key={chave}"
    )
    return int(dados["items"][0]["statistics"]["viewCount"])


def anos_programando():
    return datetime.date.today().year - ANO_INICIO


FONTES = {
    "visitas": visitas_roblox,
    "membros": membros_roblox,
    "views": views_youtube,
    "anos": anos_programando,
}


def decimal_br(valor):
    """1.2 -> '1,2'; 30.0 -> '30'."""
    texto = f"{valor:.1f}".rstrip("0").rstrip(".")
    return texto.replace(".", ",")


def arredondar(valor):
    """Arredonda pra baixo: milhões com 1 casa (até 10 mi) ou inteiro; milhares inteiros."""
    if valor >= 1_000_000:
        milhoes = valor / 1_000_000
        casas = 1 if milhoes < 10 else 0
        return "mi", math.floor(milhoes * 10**casas) / 10**casas
    return "mil", math.floor(valor / 1_000)


def formatar(valor, formato):
    if formato == "anos":
        return f"{valor} anos"
    unidade, numero = arredondar(valor)
    texto = decimal_br(numero)
    if formato == "curto":
        return f"{texto} {unidade}+"
    if formato == "longo":
        if unidade == "mil":
            return f"{texto} mil"
        return f"{texto} milhão" if numero < 2 else f"{texto} milhões"
    raise ValueError(f"formato desconhecido: {formato}")


def main():
    valores = {}
    for nome, fonte in FONTES.items():
        try:
            valores[nome] = fonte()
            print(f"{nome}: {valores[nome]}")
        except Exception as erro:  # fonte fora do ar não pode quebrar o resto
            print(f"{nome}: mantido ({erro})", file=sys.stderr)

    def trocar(m):
        abre, nome, formato, atual, fecha = m.groups()
        if nome not in valores:
            return m.group(0)
        return abre + formatar(valores[nome], formato) + fecha

    for arquivo in ARQUIVOS:
        with open(arquivo, encoding="utf-8", newline="") as f:
            texto = f.read()
        novo = MARCADOR.sub(trocar, texto)
        if novo != texto:
            with open(arquivo, "w", encoding="utf-8", newline="") as f:
                f.write(novo)
            print(f"atualizado: {arquivo.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
