# Vista explodida conceitual do Atlas (patch inteiro)

**Não é a Etapa 1 fechada.** É uma prévia visual, feita antes de chegarem os
datasheets da Analog Devices e da Nordic. As medidas vêm de `componentes.yaml`,
onde cada uma tem status próprio:

| Status | Peças |
|---|---|
| verificado (datasheet oficial) | TMP117, BQ25125, BQ2970, indutor 2,2 µH do BQ25125, BMA400 (não usado na vista) |
| documento interno da Limen, não conferido | ADXL362, MAX86141 (só largura e comprimento), MAX30208, bateria 402020 |
| provisório (tamanho genérico) | nRF52832, MAX30001, LEDs, fotodiodos, cristais, indutor do nRF52, MOSFET duplo, antena, contatos de recarga, passivos 0402 |
| estimativa (espessuras e posições) | tampa, base, janela óptica, eletrodos, adesivo, PCB Ø46 × 0,8 mm |

Combinação usada (pior caso de volume): MAX30001, ADXL362, TMP117, nRF52832 WLCSP,
BQ25125 + BQ2970. Bateria apoiada sobre a PCB sem componentes embaixo.

Ordem das camadas: tampa, bateria, PCB, base com janela óptica, eletrodos, adesivo.
Ela difere da vista do PDF da Limen, que põe os eletrodos logo abaixo da tampa,
porque eletrodos e janela óptica precisam encostar na pele.

## Espessura resultante (estimativa, montado)

| Item | mm |
|---|---|
| Componentes na face da pele (maior: ADXL362) | 1,06 |
| PCB | 0,80 |
| Bateria 4,0 + 0,4 de inchaço | 4,40 |
| Pilha PCB + componentes + bateria | 6,26 |
| Patch, do adesivo ao topo da tampa (com folgas de 0,2 e paredes de 0,8) | 8,56 |
| Patch, da face do eletrodo ao topo da tampa | 9,26 |

## Arquivos

- `saida/atlas_explodida.step`: montagem explodida (volumes simples)
- `saida/atlas_montado.step`: mesma montagem, fechada
- `saida/atlas_explodida_limpa.png`, `saida/atlas_explodida_legendas.png`,
  `saida/atlas_explodida_baixo_legendas.png`, `saida/pcb_face_oposta.png`,
  `saida/pcb_face_pele.png`

As trilhas de sinal não estão desenhadas; o meandro da antena é ilustrativo.

## Como regerar

```bash
pip install cadquery pyyaml
python3 gerar_explodida.py
npm install three@0.170.0 --prefix /caminho/qualquer
node render/render.js /caminho/qualquer/node_modules . render/vistas.json
```

O render usa o Playwright e o Chromium já instalados.
