"""Valida public/videos.json antes do merge automático.

Uso: python validar_videos.py <videos.json da main> <videos.json do PR>
Falha (exit 1) se algo estiver errado ou se algum vídeo existente sumir.
"""
import json
import re
import sys
from datetime import datetime

TEMAS = {"Empresas", "Brasil", "Mundo"}
HOSTS = {
    "instagram": r"https://(www\.)?instagram\.com/",
    "tiktok": r"https://(www\.)?tiktok\.com/@fatosdefortuna/video/\d+",
    "facebook": r"https://(www\.)?facebook\.com/",
    "youtube": r"https://(www\.)?youtube\.com/(shorts/|watch\?v=)[\w-]+",
}
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")

erros = []


def erro(msg):
    erros.append(msg)


def carregar(caminho):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


base = carregar(sys.argv[1])
novo = carregar(sys.argv[2])

if not isinstance(novo, list):
    erro("videos.json precisa ser uma lista")
    novo = []

slugs = set()
for i, v in enumerate(novo):
    nome = v.get("slug", f"item {i}") if isinstance(v, dict) else f"item {i}"
    if not isinstance(v, dict):
        erro(f"{nome}: não é um objeto")
        continue
    for campo in ("slug", "titulo", "resumo", "tema", "publicado", "duracao", "links"):
        if campo not in v:
            erro(f"{nome}: falta o campo '{campo}'")
    slug = v.get("slug", "")
    if not SLUG.match(str(slug)):
        erro(f"{nome}: slug inválido")
    if slug in slugs:
        erro(f"{nome}: slug repetido")
    slugs.add(slug)
    if v.get("tema") not in TEMAS:
        erro(f"{nome}: tema '{v.get('tema')}' fora de {sorted(TEMAS)}")
    for t in v.get("tambem", []):
        if t not in TEMAS:
            erro(f"{nome}: tema extra '{t}' inválido")
    try:
        d = datetime.fromisoformat(str(v.get("publicado")))
        if d.tzinfo is None:
            erro(f"{nome}: 'publicado' sem fuso (use -03:00)")
    except ValueError:
        erro(f"{nome}: data 'publicado' inválida")
    if not isinstance(v.get("duracao"), (int, float)) or v.get("duracao", 0) <= 0:
        erro(f"{nome}: duração inválida")
    if "video" in v:
        if not re.match(rf"^/v/{re.escape(slug)}(-[a-z0-9]+)?\.mp4$", str(v["video"])):
            erro(f"{nome}: 'video' deve ser /v/{slug}.mp4 (ou /v/{slug}-x.mp4)")
    elif "youtube" not in v:
        erro(f"{nome}: precisa de 'video' ou 'youtube'")
    links = v.get("links", {})
    if not isinstance(links, dict):
        erro(f"{nome}: 'links' precisa ser um objeto")
        links = {}
    for rede, url in links.items():
        padrao = HOSTS.get(rede)
        if not padrao:
            erro(f"{nome}: rede desconhecida '{rede}'")
        elif not re.match(padrao, str(url)):
            erro(f"{nome}: link de {rede} estranho: {url}")

sumiram = {v.get("slug") for v in base if isinstance(v, dict)} - slugs
if sumiram:
    erro(f"vídeos removidos (precisa do Celio): {sorted(sumiram)}")

if erros:
    print("videos.json REPROVADO:")
    for e in erros:
        print(" -", e)
    sys.exit(1)
print(f"videos.json ok: {len(novo)} vídeos")
