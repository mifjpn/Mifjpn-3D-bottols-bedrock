# Mifjpn 3D Bottles PBR — Bedrock Edition

![Bedrock](https://img.shields.io/badge/Bedrock_Edition-26.0%2B-0078D4?style=flat-square)
![Engine](https://img.shields.io/badge/min__engine__version-1.26.0-1f6feb?style=flat-square)
![Geometry](https://img.shields.io/badge/3D_Attachables-8_Bottle_Types-0d9488?style=flat-square)
![Pipeline](https://img.shields.io/badge/RenderDragon-Vibrant_Visuals_PBR-8957e5?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-2ea043?style=flat-square)

Procedural **3D Attachable Flask Geometries & 128x128 Refractive Crystal PBR Bottle Overlay (`Mifjpn-3D-Bottles-Bedrock.mcpack`)** engineered for **Minecraft Bedrock Edition 26.0+** (`min_engine_version: 1.26.0`, RenderDragon / Vibrant Visuals).

外部アセットを使用せず、統合版ネイティブの 3D Attachable ジオメトリ（1人称・3人称の手持ち立体フラスコ全8種）と、128x128 ガラス屈折法線（`_normal`）・発光液体コア（`_mer`）を `NumPy` + `Pillow` から自動合成する、統合版 **Minecraft Bedrock Edition 26.0+** 向けの立体ボトル PBR オーバーレイパック（MITライセンス）です。

---

## Key Features / 技術仕様

* **Native Bedrock 3D Attachable Flasks (`attachables/` + `models/entity/*.geo.json`)**
  * Full 3D first-person & third-person handheld meshes featuring outer crystal glass hull, neck collar, flanged rim, porous cork stopper, and inner suspended liquid core across all 8 bottle types:
    * `glass_bottle`, `potion`, `splash_potion` (angled throw flask), `lingering_potion` (wide basin flask), `honey_bottle`, `dragon_breath`, `experience_bottle`, and `ominous_bottle`.
* **128x128 Refractive Crystal & Emissive Liquid PBR (`_normal` + `_mer` + `.texture_set.json`)**
  * DirectX (`-Y`) hand-blown superellipse dome normals with low-roughness specular glass (`R=22..24`), porous cork normals (`R=198`), and radiant emissive cores for Experience (`E=230`), Dragon's Breath (`E=195`), and Ominous Bottles (`E=165`).

---

## Architecture / モジュール構成

| Path | Description |
| :--- | :--- |
| **`Mifjpn-3D-Bottles-Bedrock.mcpack`** | Compiled Bedrock 26.0+ 3D attachable & 128x PBR bottle overlay |
| `Mifjpn-3D-Bottles-Bedrock/` | Unpacked 3D geometries, attachables, hold animations, PBR textures & `pack_icon.png` |
| `bottles_solver.py` | Noise perturbation, Gaussian solver & DirectX (`-Y`) normal/MER serializer |
| `bottles_assets.py` | 3D `.geo.json` / attachable builder, 3D PBR UV atlases, 128x item PBR & trio `pack_icon.png` |
| `build_bottles_bedrock.py` | Clean build & `.mcpack` packager |

---

## Installation & Load Order / 導入と推奨ロード順

Import `Mifjpn-3D-Bottles-Bedrock.mcpack` into Minecraft Bedrock Edition 26.0+ and place it **above** your base texture pack in **Active Resource Packs**:
（`.mcpack` を開くと、統合版へのインポートができます。リソースパック画面でベーステクスチャより**上**に配置してください）

1. **[`Mifjpn-PT-Clouds-Refurbish-Bedrock-Shader.mcpack`](https://github.com/mifjpn/mifjpn-pt-clouds-refurbish-addon)** *(or Clouds / Standard PT shader)*
2. **`Mifjpn-3D-Bottles-Bedrock.mcpack`** — *3D attachable flasks & 128x refractive PBR bottles*
3. **[`Mifjpn-Bow-Arrow-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Bow-Arrow-betrock)** *(128x 3D-relief bow & arrow PBR overlay)*
4. **[`Mifjpn-Fire3D-Bedrock.mcpack`](https://github.com/mifjpn/Mifjpn-Fire3D-bedrock)** *(3D-relief fire & campfire PBR overlay)*
5. **[`Mifjpn-x128-FastLeaves.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Optional opaque foliage overlay)*
6. **[`Mifjpn-x128-Texture.mcpack`](https://github.com/mifjpn/Mifjpn-x128-bedrock-texture)** *(Base 128x128 PBR material pack)*

---

## License

MIT License
