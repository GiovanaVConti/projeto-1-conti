"""Gera a vista explodida CONCEITUAL do Limen Atlas (patch inteiro).

Lê as medidas de componentes.yaml e as camadas/posições de explodida.yaml.
Saídas (pasta saida/):
  atlas_explodida.step  - montagem explodida (volumes simples)
  atlas_montado.step    - mesma montagem, sem explosão
  atlas_explodida.glb   - para o render
  cena.json             - status de cada peça, âncoras de legenda e espessuras

Estudo de volume. Não é PCB pronta para fabricação.
"""
import json
import math
import pathlib

import cadquery as cq
import yaml

AQUI = pathlib.Path(__file__).parent
SAIDA = AQUI / "saida"
SAIDA.mkdir(exist_ok=True)

comp = {c["id"]: c for c in yaml.safe_load(open(AQUI / "componentes.yaml"))["componentes"]}
cfg = yaml.safe_load(open(AQUI / "explodida.yaml"))

PCB_D = cfg["pcb"]["diametro"]
PCB_T = cfg["pcb"]["espessura"]
E = cfg["explosao_mm"]
FOLGA = 0.2  # folga entre componente e peça plástica (estimativa)

# ---------- cores ----------
COR = {
    "epoxi": (0.07, 0.07, 0.08),
    "wlcsp": (0.16, 0.18, 0.24),
    "passivo": (0.72, 0.58, 0.40),
    "cristal": (0.78, 0.79, 0.81),
    "indutor": (0.22, 0.22, 0.24),
    "led_vermelho": (0.90, 0.25, 0.22),
    "led_ir": (0.45, 0.30, 0.45),
    "fotodiodo": (0.12, 0.12, 0.20),
    "ouro": (0.92, 0.72, 0.28),
    "pcb": (0.05, 0.30, 0.20),
    "fr4": (0.60, 0.62, 0.48),
}
ESTILO = {
    "tmp117": "epoxi", "adxl362": "epoxi", "bma400": "epoxi", "bq2970": "epoxi",
    "mosfet_protecao": "epoxi", "nrf52832": "wlcsp", "max30001": "wlcsp",
    "max86141": "wlcsp", "bq25125": "wlcsp", "cristal_32m": "cristal",
    "cristal_32k": "cristal", "indutor_nrf": "indutor", "indutor_bq25125": "indutor",
    "fotodiodo_ppg": "fotodiodo", "contato_carga": "ouro", "antena_trilha": "ouro",
    "passivo_0402": "passivo",
}


def dim(cid):
    c = comp[cid]
    return c["comprimento"]["valor"], c["largura"]["valor"], c["altura_max"]["valor"]


def status(cid):
    """Pior status entre comprimento, largura e altura."""
    ordem = ["verificado", "doc_interno", "estimativa", "provisorio", "pendente"]
    c = comp[cid]
    st = [c[k]["status"] for k in ("comprimento", "largura", "altura_max")]
    return max(st, key=lambda s: ordem.index(s) if s in ordem else len(ordem))


def caixa(l, w, h, chanfro=True):
    b = cq.Workplane("XY").box(l, w, h, centered=(True, True, False))
    if chanfro and min(l, w, h) > 0.3:
        b = b.edges("|Z").chamfer(min(0.05, min(l, w) * 0.05))
    return b


assy = cq.Assembly(name="atlas")
montado = cq.Assembly(name="atlas_montado")
cena = {"pecas": [], "ancoras": {}}


def add(nome, obj, cor, dz, status_="estimativa", camada=None, ancora=None):
    """Adiciona a peça nas duas montagens (explodida e montada)."""
    c = cq.Color(*cor, 1.0) if len(cor) == 3 else cq.Color(*cor)
    assy.add(obj, name=nome, color=c, loc=cq.Location((0, 0, dz)))
    montado.add(obj, name=nome, color=c)
    cena["pecas"].append({"nome": nome, "status": status_, "camada": camada})
    if ancora is not None:
        cena["ancoras"][nome] = [ancora[0], ancora[1], ancora[2] + dz]


# ---------- alturas ----------
pele = cfg["posicoes"]["pele"]
oposta = cfg["posicoes"]["oposta"]
h_pele = max(dim(p["id"])[2] for p in pele)
bat = comp["bateria_402020"]
BAT_L, BAT_W, BAT_H = dim("bateria_402020")
BAT_INCH = bat["folga_inchaco"]["valor"]
h_oposta_comp = max(dim(p["id"])[2] for p in oposta)
h_oposta = max(BAT_H + BAT_INCH, h_oposta_comp)

cam = {c["id"]: c for c in cfg["camadas"]}
BASE_T = cam["base"]["espessura"]
ADES_T = cam["adesivo"]["espessura"]
ELET_T = cam["eletrodos"]["espessura"]
PAREDE = cam["tampa"]["parede"]

z_base_topo = -(h_pele + FOLGA)
z_base_fundo = z_base_topo - BASE_T
z_ades_fundo = z_base_fundo - ADES_T
z_tampa_topo = PCB_T + h_oposta + FOLGA + PAREDE

# deslocamento de explosão por camada
DZ = {"tampa": 2.3 * E, "bateria": 1.1 * E, "pcb": 0.0, "base": -1.0 * E,
      "eletrodos": -2.0 * E, "adesivo": -2.9 * E}

# ---------- PCB ----------
pcb = cq.Workplane("XY").circle(PCB_D / 2).extrude(PCB_T)
add("PCB", pcb, COR["pcb"], DZ["pcb"], "estimativa", "pcb", (PCB_D / 2 * 0.7, -PCB_D / 2 * 0.7, PCB_T))

# zona livre de cobre da antena (as duas faces), recortada no círculo
a = cfg["antena_area_livre"]
disco = cq.Workplane("XY").circle(PCB_D / 2 - 0.01).extrude(PCB_T + 0.02).translate((0, 0, -0.01))
zona = (cq.Workplane("XY").center((a["x0"] + a["x1"]) / 2, (a["y0"] + a["y1"]) / 2)
        .rect(a["x1"] - a["x0"], a["y1"] - a["y0"]).extrude(PCB_T + 0.02).translate((0, 0, -0.01)))
add("PCB_area_livre_antena", zona.intersect(disco), COR["fr4"], DZ["pcb"], "provisorio", "pcb",
    ((a["x0"] + a["x1"]) / 2, 0, PCB_T))

# pads dos eletrodos na face da pele
pe = cfg["pads_eletrodo"]
for i, (x, y) in enumerate(pe["posicoes"]):
    pad = cq.Workplane("XY").circle(pe["diametro"] / 2).extrude(0.035).translate((x, y, -0.035))
    add(f"PCB_pad_eletrodo_{i+1}", pad, COR["ouro"], DZ["pcb"], "estimativa", "pcb", (x, y, -0.035))


def passivos(chip, x, y, l, w, lado, n, face, dz, st):
    """Fila(s) de 0402 encostadas em um lado do chip, 0,25 mm de folga."""
    pl, pw, ph = dim("passivo_0402")
    g = 0.25
    pitch = pw + g
    if lado in ("abaixo", "acima"):
        por_fila = max(1, int((l + 1.5) // pitch))
    else:
        por_fila = max(1, int((w + 1.5) // pitch))
    for k in range(n):
        fila, col = divmod(k, por_fila)
        off = (col - (min(n - fila * por_fila, por_fila) - 1) / 2) * pitch
        dist = g + pl / 2 + fila * (pl + g)
        if lado == "abaixo":
            px, py, rot = x + off, y - w / 2 - dist, 90
        elif lado == "acima":
            px, py, rot = x + off, y + w / 2 + dist, 90
        elif lado == "esquerda":
            px, py, rot = x - l / 2 - dist, y + off, 0
        else:
            px, py, rot = x + l / 2 + dist, y + off, 0
        corpo = caixa(pl, pw, ph, chanfro=False).rotate((0, 0, 0), (0, 0, 1), rot)
        if face == "pele":
            corpo = corpo.mirror("XY")
            z0 = 0.0
        else:
            z0 = PCB_T
        add(f"{chip}_passivo_{k+1}", corpo.translate((px, py, z0)), COR["passivo"], dz, st, "pcb")


def colocar(lista, face):
    contagem = {}
    for p in lista:
        cid = p["id"]
        contagem[cid] = contagem.get(cid, 0) + 1
        nome = p.get("nome") or comp[cid]["parte"]
        tag = f"{cid}_{contagem[cid]}" if contagem[cid] > 1 or comp[cid].get("quantidade") else cid
        l, w, h = dim(cid)
        corpo = caixa(l, w, h).rotate((0, 0, 0), (0, 0, 1), p.get("rot", 0))
        if face == "pele":
            corpo = corpo.mirror("XY")
            z0, za = 0.0, -h
        else:
            z0, za = PCB_T, PCB_T + h
        if cid == "antena_trilha":  # desenhada abaixo como meandro; aqui só a âncora
            cena["ancoras"][tag] = [p["x"], p["y"], za + DZ["pcb"]]
            continue
        cor = COR[ESTILO.get(cid, "epoxi")]
        if cid == "led_ppg":
            cor = COR["led_ir"] if "infravermelho" in nome.lower() else COR["led_vermelho"]
        add(tag, corpo.translate((p["x"], p["y"], z0)), cor, DZ["pcb"], status(cid), "pcb",
            (p["x"], p["y"], za))
        lado = p.get("passivos")
        if lado:
            n = cfg["passivos_por_chip"].get(cid)
            st = "verificado" if n is not None else "provisorio"
            if n is None:
                n = cfg.get("passivos_provisorios", {}).get(cid, comp[cid].get("passivos_provisorios", 0))
            lr, wr = (l, w) if p.get("rot", 0) % 180 == 0 else (w, l)
            passivos(cid, p["x"], p["y"], lr, wr, lado, n, face, DZ["pcb"], st)


colocar(pele, "pele")
colocar(oposta, "oposta")

# trilha da antena (meandro ilustrativo dentro da zona livre)
ax = (a["x0"] + a["x1"]) / 2
pts = []
for i in range(7):
    yy = -6 + i * 2.0
    pts += [(ax - 1.6, yy), (ax + 1.6, yy)] if i % 2 == 0 else [(ax + 1.6, yy), (ax - 1.6, yy)]
trilha = cq.Workplane("XY").polyline(pts).offset2D(0.2).extrude(0.035).translate((0, 0, PCB_T))
add("antena_trilha_meandro", trilha, COR["ouro"], DZ["pcb"], "provisorio", "pcb")

# ---------- bateria ----------
bx, by = cam["bateria"]["centro"]
corpo_bat = (cq.Workplane("XY").box(BAT_L, BAT_W, BAT_H, centered=(True, True, False))
             .edges("|X or |Y").fillet(0.9).translate((bx, by, PCB_T)))
add("bateria_402020", corpo_bat, tuple(cam["bateria"]["cor"]), DZ["bateria"],
    status("bateria_402020"), "bateria", (bx, by, PCB_T + BAT_H))
for i, ty in enumerate((3.0, 7.0)):  # abas para o lado da proteção (estimativa)
    aba = (cq.Workplane("XY").box(3.0, 2.0, 0.1, centered=(False, True, False))
           .translate((bx - BAT_L / 2 - 3.0, ty, PCB_T + BAT_H / 2)))
    add(f"bateria_aba_{i+1}", aba, (0.70, 0.70, 0.72), DZ["bateria"], "estimativa", "bateria")

# ---------- tampa (casca) ----------
t = cam["tampa"]
R = t["diametro"] / 2
alt_tampa = z_tampa_topo - z_base_topo
casca = (cq.Workplane("XY").circle(R).extrude(alt_tampa).edges(">Z").fillet(2.5)
         .faces("<Z").shell(-PAREDE).translate((0, 0, z_base_topo)))
for (x, y) in [(p["x"], p["y"]) for p in oposta if p["id"] == "contato_carga"]:
    furo = cq.Workplane("XY").circle(1.0).extrude(alt_tampa + 2).translate((x, y, z_base_topo - 1))
    casca = casca.cut(furo)
add("tampa", casca, tuple(t["cor"]), DZ["tampa"], "estimativa", "tampa", (R * 0.55, R * 0.55, z_tampa_topo - 0.8))

# ---------- base com janela óptica ----------
b = cam["base"]
base = cq.Workplane("XY").circle(b["diametro"] / 2).extrude(BASE_T).translate((0, 0, z_base_fundo))
jx, jy = b["janela"]["centro"]
jl, jw = b["janela"]["tamanho"]
janela_furo = (cq.Workplane("XY").center(jx, jy).rect(jl, jw).extrude(BASE_T + 2)
               .edges("|Z").fillet(1.0).translate((0, 0, z_base_fundo - 1)))
base = base.cut(janela_furo)
for (x, y) in cam["eletrodos"]["posicoes"]:
    base = base.cut(cq.Workplane("XY").circle(2.0).extrude(BASE_T + 2).translate((x, y, z_base_fundo - 1)))
add("base", base, tuple(b["cor"]), DZ["base"], "estimativa", "base", (b["diametro"] / 2 * 0.75, -b["diametro"] / 2 * 0.5, z_base_topo))
janela = (cq.Workplane("XY").center(jx, jy).rect(jl - 0.1, jw - 0.1).extrude(BASE_T)
          .edges("|Z").fillet(0.95).translate((0, 0, z_base_fundo)))
add("janela_optica", janela, (0.75, 0.85, 0.95, 0.45), DZ["base"], "estimativa", "base", (jx + jl / 2, jy, z_base_topo))

# ---------- eletrodos ----------
el = cam["eletrodos"]
for i, (x, y) in enumerate(el["posicoes"]):
    gel = cq.Workplane("XY").circle(el["diametro"] / 2).extrude(ELET_T * 0.7).translate((x, y, z_base_fundo - ELET_T))
    snap = cq.Workplane("XY").circle(1.8).extrude(ELET_T * 0.3 + BASE_T).translate((x, y, z_base_fundo - ELET_T * 0.3))
    add(f"eletrodo_{i+1}_hidrogel", gel, tuple(el["cor"]), DZ["eletrodos"], "estimativa", "eletrodos",
        (x, y, z_base_fundo - ELET_T * 0.3))
    add(f"eletrodo_{i+1}_snap", snap, (0.80, 0.80, 0.82), DZ["eletrodos"], "estimativa", "eletrodos")

# ---------- adesivo de silicone ----------
ad = cam["adesivo"]
adesivo = cq.Workplane("XY").circle(ad["diametro"] / 2).extrude(ADES_T).translate((0, 0, z_ades_fundo))
adesivo = adesivo.cut(cq.Workplane("XY").center(jx, jy).rect(jl + 1, jw + 1).extrude(2).translate((0, 0, z_ades_fundo - 1)))
for (x, y) in el["posicoes"]:
    adesivo = adesivo.cut(cq.Workplane("XY").circle(el["diametro"] / 2 + 0.5).extrude(2).translate((x, y, z_ades_fundo - 1)))
add("adesivo", adesivo, tuple(ad["cor"]), DZ["adesivo"], "estimativa", "adesivo",
    (ad["diametro"] / 2 * 0.8, ad["diametro"] / 2 * 0.45, z_ades_fundo + ADES_T))

# ---------- espessuras ----------
z_pele = min(z_ades_fundo, z_base_fundo - ELET_T)
cena["espessuras_mm"] = {
    "componentes_face_pele_max": round(h_pele, 3),
    "pcb": PCB_T,
    "bateria_com_inchaco": round(BAT_H + BAT_INCH, 3),
    "componentes_face_oposta_max_fora_bateria": round(h_oposta_comp, 3),
    "pilha_pcb_componentes_bateria": round(h_pele + PCB_T + h_oposta, 3),
    "patch_adesivo_ate_topo_tampa": round(z_tampa_topo - z_ades_fundo, 3),
    "patch_eletrodo_ate_topo_tampa": round(z_tampa_topo - z_pele, 3),
    "premissas": {"folga_plastico": FOLGA, "parede_tampa": PAREDE, "base": BASE_T,
                  "adesivo": ADES_T, "eletrodo": ELET_T},
}
cena["camadas"] = {c["id"]: c["nome"] for c in cfg["camadas"]}
cena["contorno_bateria"] = [bx - BAT_L / 2, by - BAT_W / 2, bx + BAT_L / 2, by + BAT_W / 2]
cena["pcb_diametro"] = PCB_D
cena["dz"] = DZ

assy.export(str(SAIDA / "atlas_explodida.step"), "STEP")
montado.export(str(SAIDA / "atlas_montado.step"), "STEP")
assy.export(str(SAIDA / "atlas_explodida.glb"), "GLTF", tolerance=0.02, angularTolerance=0.1)
json.dump(cena, open(SAIDA / "cena.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(cena["espessuras_mm"], indent=1))
print("peças:", len(cena["pecas"]))
