from pathlib import Path
import numpy as np
from PIL import Image

from bottles_solver import fbm_2d, height_to_normal_dx, save_pbr_triplet, write_json_nobom

BOTTLE_SPECS = [
    ("glass_bottle",      "potion_bottle_empty",     "standard", None,                   0,   101),
    ("potion",            "potion_bottle_drinkable", "standard", (0.22, 0.56, 0.96),    65,   131),
    ("splash_potion",     "potion_bottle_splash",    "splash",   (0.24, 0.68, 0.98),    75,   163),
    ("lingering_potion",  "potion_bottle_lingering", "linger",   (0.68, 0.34, 0.96),   110,   197),
    ("honey_bottle",      "honey_bottle",            "jar",      (0.95, 0.64, 0.12),    32,   229),
    ("dragon_breath",     "dragons_breath",          "standard", (0.86, 0.24, 0.92),   195,   263),
    ("experience_bottle", "experience_bottle",       "standard", (0.52, 0.96, 0.26),   230,   293),
    ("ominous_bottle",    "ominous_bottle",          "ominous",  (0.16, 0.36, 0.44),   165,   331),
]

def synthesize_bottle_2d_pbr(shape_mode: str, liq_col, emissive_lvl: int, seed: int, res: int = 128):
    ux = np.linspace(-1.0, 1.0, res, dtype=np.float32)
    vy = np.linspace(0.0, 1.0, res, dtype=np.float32)
    yy, xx = np.meshgrid(vy, ux, indexing="ij")

    jit = (fbm_2d(xx * 10.0 + 3.0, yy * 10.0, octaves=3, seed=seed) - 0.5) * 0.018
    px, py = xx + jit, yy

    if shape_mode == "splash":
        px = px - 0.08 * (0.5 - py)
        body_cy, body_ry, body_rx = 0.66, 0.25, 0.46
        neck_y0, neck_y1, neck_w = 0.22, 0.45, 0.16
    elif shape_mode == "linger":
        body_cy, body_ry, body_rx = 0.68, 0.20, 0.54
        neck_y0, neck_y1, neck_w = 0.30, 0.50, 0.17
    elif shape_mode == "jar":
        body_cy, body_ry, body_rx = 0.62, 0.29, 0.42
        neck_y0, neck_y1, neck_w = 0.20, 0.36, 0.26
    else:
        body_cy, body_ry, body_rx = 0.65, 0.26, 0.42
        neck_y0, neck_y1, neck_w = 0.20, 0.43, 0.16

    body_d = (np.abs(px) / body_rx) ** 2.6 + (np.abs(py - body_cy) / body_ry) ** 2.6
    in_body = body_d <= 1.0
    in_neck = (py >= neck_y0) & (py <= neck_y1) & (np.abs(px) <= neck_w)
    in_rim = (py >= neck_y0 - 0.045) & (py <= neck_y0 + 0.025) & (np.abs(px) <= neck_w * 1.32)
    in_cork = (py >= neck_y0 - 0.105) & (py < neck_y0 - 0.015) & (np.abs(px) <= neck_w * 0.88)
    in_glass = in_body | in_neck | in_rim

    half_w = np.where(in_body, body_rx * np.maximum(1.0 - (np.abs(py - body_cy) / body_ry) ** 2.6, 0.02) ** (1.0 / 2.6), neck_w)
    half_w = np.where(in_rim, neck_w * 1.32, half_w)
    norm_x = np.clip(px / np.maximum(half_w, 1e-4), -1.0, 1.0)
    cyl_z = np.sqrt(np.clip(1.0 - norm_x ** 2, 0.0, 1.0))
    fresnel = np.power(1.0 - cyl_z, 2.2)

    glass_tint = np.array([0.74, 0.88, 0.96], np.float32) if shape_mode != "ominous" else np.array([0.36, 0.48, 0.54], np.float32)
    spec_streak = np.exp(-((norm_x + 0.46) ** 2) / 0.018) * 0.72 + np.exp(-((norm_x - 0.58) ** 2) / 0.009) * 0.35

    rgb = np.zeros((res, res, 3), dtype=np.float32)
    alpha = np.zeros((res, res), dtype=np.float32)

    glass_rgb = glass_tint * (0.45 + 0.55 * fresnel[..., None]) + spec_streak[..., None]
    glass_a = np.where(in_glass, np.clip(0.36 + 0.56 * fresnel + spec_streak * 0.45, 0.0, 0.96), 0.0)
    rgb = np.where(in_glass[..., None], np.clip(glass_rgb, 0.0, 1.0), rgb)
    alpha = np.where(in_glass, glass_a, alpha)

    emissive = np.zeros((res, res), dtype=np.uint8)
    if liq_col is not None:
        meniscus = body_cy - body_ry * 0.28 + 0.025 * np.sin(px * 7.5 + seed)
        inner_d = (np.abs(px) / (body_rx * 0.83)) ** 2.6 + (np.abs(py - body_cy) / (body_ry * 0.83)) ** 2.6
        in_liq = (inner_d <= 1.0) & (py >= meniscus)
        swirl = fbm_2d(px * 9.0, py * 9.0, octaves=4, seed=seed + 19)
        base_c = np.array(liq_col, dtype=np.float32)

        if shape_mode == "ominous":
            caustic = np.clip((swirl - 0.45) * 2.8, 0.0, 1.0)
            l_rgb = base_c * (0.65 + 0.55 * cyl_z[..., None]) + np.array([0.25, 0.82, 0.78], np.float32) * caustic[..., None] * 0.55
        elif emissive_lvl >= 180:
            spark = np.clip((swirl - 0.52) * 3.4, 0.0, 1.0)
            l_rgb = base_c * (0.78 + 0.40 * cyl_z[..., None]) + np.array([0.95, 0.98, 0.75], np.float32) * spark[..., None] * 0.65
        else:
            l_rgb = base_c * (0.68 + 0.44 * cyl_z[..., None] + 0.22 * (swirl[..., None] - 0.5))

        meniscus_hi = np.exp(-((py - meniscus) ** 2) / 0.00045) * (inner_d <= 1.0)
        l_rgb = np.clip(l_rgb + meniscus_hi[..., None] * 0.35 + spec_streak[..., None] * 0.52, 0.0, 1.0)
        rgb = np.where(in_liq[..., None], l_rgb, rgb)
        alpha = np.where(in_liq, np.maximum(alpha, 0.94), alpha)
        emissive = np.where(in_liq, int(emissive_lvl), 0).astype(np.uint8)

    cork_n = fbm_2d(px * 26.0, py * 26.0, octaves=4, seed=seed + 47)
    cork_cyl = np.sqrt(np.clip(1.0 - (px / (neck_w * 0.88)) ** 2, 0.0, 1.0))
    cork_base = np.array([0.58, 0.40, 0.22], np.float32) if shape_mode != "ominous" else np.array([0.28, 0.24, 0.30], np.float32)
    cork_rgb = cork_base * (0.68 + 0.45 * cork_n[..., None]) * (0.65 + 0.45 * cork_cyl[..., None])
    rgb = np.where(in_cork[..., None], np.clip(cork_rgb, 0.0, 1.0), rgb)
    alpha = np.where(in_cork, 1.0, alpha)

    height = np.zeros((res, res), dtype=np.float32)
    height = np.where(in_glass, 0.35 + cyl_z * 0.55, height)
    height = np.where(in_rim, 0.52 + cyl_z * 0.46, height)
    height = np.where(in_cork, 0.45 + cork_cyl * 0.38 + cork_n * 0.12, height)

    rough = np.where(in_cork, 198, np.where(in_glass, 24, 200)).astype(np.uint8)
    metal = np.where(in_rim & (shape_mode == "ominous"), 190, 0).astype(np.uint8)

    rgba = np.concatenate([
        np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8),
        np.clip(np.rint(alpha[..., None] * 255.0), 0, 255).astype(np.uint8),
    ], axis=-1)
    norm = height_to_normal_dx(height, strength=3.8)
    mer = np.stack([metal, emissive, rough, np.full((res, res), 255, dtype=np.uint8)], axis=-1)
    return rgba, norm, mer

def synthesize_3d_atlas_pbr(out_dir: Path, stem: str, liq_col, emissive_lvl: int, seed: int, ominous: bool = False):
    s = 64
    yy, xx = np.meshgrid(np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), np.linspace(0.0, 1.0, s, endpoint=False, dtype=np.float32), indexing="ij")
    n1 = fbm_2d(xx * 18.0, yy * 18.0, octaves=4, seed=seed)

    rgb = np.zeros((s, s, 3), dtype=np.float32)
    alpha = np.full((s, s), 255, dtype=np.uint8)
    height = np.zeros((s, s), dtype=np.float32)
    metal = np.zeros((s, s), dtype=np.uint8)
    emissive = np.zeros((s, s), dtype=np.uint8)
    rough = np.full((s, s), 32, dtype=np.uint8)

    tl = (xx < 0.5) & (yy < 0.5)
    bx = np.abs((xx * 4.0) % 1.0 - 0.5) * 2.0
    by = np.abs((yy * 4.0) % 1.0 - 0.5) * 2.0
    edge = np.maximum(bx, by)
    g_col = np.array([0.42, 0.54, 0.62], np.float32) if ominous else np.array([0.80, 0.92, 0.98], np.float32)
    rgb = np.where(tl[..., None], np.clip(g_col * (0.72 + 0.35 * edge[..., None]), 0.0, 1.0), rgb)
    alpha = np.where(tl, np.clip(np.rint((0.34 + 0.48 * (edge ** 2)) * 255.0), 60, 235), alpha).astype(np.uint8)
    height = np.where(tl, 0.65 - 0.22 * (edge ** 2), height)
    rough = np.where(tl, 22, rough)

    tr = (xx >= 0.5) & (yy < 0.5)
    c_col = np.array([0.28, 0.24, 0.32], np.float32) if ominous else np.array([0.60, 0.42, 0.23], np.float32)
    rgb = np.where(tr[..., None], c_col * (0.70 + 0.45 * n1[..., None]), rgb)
    height = np.where(tr, 0.50 + 0.30 * n1, height)
    rough = np.where(tr, 196, rough)

    bl = (xx < 0.5) & (yy >= 0.5)
    if liq_col is not None:
        lc = np.array(liq_col, dtype=np.float32)
        wave = 0.75 + 0.38 * n1[..., None]
        rgb = np.where(bl[..., None], np.clip(lc * wave, 0.0, 1.0), rgb)
        alpha = np.where(bl, 232, alpha).astype(np.uint8)
        emissive = np.where(bl, int(emissive_lvl), emissive).astype(np.uint8)
        rough = np.where(bl, 36, rough)
    else:
        alpha = np.where(bl, 0, alpha).astype(np.uint8)

    br = (xx >= 0.5) & (yy >= 0.5)
    m_col = np.array([0.34, 0.44, 0.48], np.float32) if ominous else np.array([0.78, 0.86, 0.92], np.float32)
    rgb = np.where(br[..., None], m_col * (0.80 + 0.25 * n1[..., None]), rgb)
    metal = np.where(br, 210 if ominous else 90, metal).astype(np.uint8)
    rough = np.where(br, 58, rough).astype(np.uint8)
    height = np.where(br, 0.75, height)

    rgba = np.concatenate([np.clip(np.rint(rgb * 255.0), 0, 255).astype(np.uint8), alpha[..., None]], axis=-1)
    norm = height_to_normal_dx(height, strength=3.4)
    mer = np.stack([metal, emissive, rough, np.full((s, s), 255, dtype=np.uint8)], axis=-1)
    save_pbr_triplet(out_dir, stem, rgba, norm, mer)

def build_3d_bottle_geometries_and_attachables(pack_root: Path):
    models_dir = pack_root / "models" / "entity"
    att_dir = pack_root / "attachables"
    ent_tex_dir = pack_root / "textures" / "entity" / "mifjpn_bottles"

    geo_profiles = {
        "standard": {"geo_id": "geometry.mifjpn.bottle_standard", "bw": 5.0, "bh": 6.5, "tilt": [0, 0, 0]},
        "splash":   {"geo_id": "geometry.mifjpn.bottle_splash",   "bw": 5.4, "bh": 5.8, "tilt": [0, 0, -14]},
        "linger":   {"geo_id": "geometry.mifjpn.bottle_linger",   "bw": 6.4, "bh": 4.6, "tilt": [0, 0, 0]},
        "jar":      {"geo_id": "geometry.mifjpn.bottle_jar",      "bw": 5.6, "bh": 7.0, "tilt": [0, 0, 0]},
        "ominous":  {"geo_id": "geometry.mifjpn.bottle_ominous",  "bw": 4.8, "bh": 7.2, "tilt": [0, 0, 0]},
    }

    for mode, gp in geo_profiles.items():
        bw, bh = gp["bw"], gp["bh"]
        hw = bw * 0.5
        lw, lh = bw - 1.1, max(bh - 1.6, 2.2)
        hlw = lw * 0.5

        write_json_nobom(models_dir / f"mifjpn_bottle_{mode}.geo.json", {
            "format_version": "1.12.0",
            "minecraft:geometry": [{
                "description": {
                    "identifier": gp["geo_id"],
                    "texture_width": 64,
                    "texture_height": 64,
                    "visible_bounds_width": 2,
                    "visible_bounds_height": 2,
                    "visible_bounds_offset": [0, 0.25, 0]
                },
                "bones": [
                    {"name": "root_item", "pivot": [0, 0, 0], "binding": "q.item_slot_to_bone_name(c.item_slot)"},
                    {
                        "name": "bottle_hull", "parent": "root_item", "pivot": [0, 2, 0], "rotation": gp["tilt"],
                        "cubes": [
                            {"origin": [-hw, 0.0, -hw], "size": [bw, bh, bw], "uv": [0, 0]},
                            {"origin": [-1.5, bh, -1.5], "size": [3.0, 2.2, 3.0], "uv": [32, 32]},
                            {"origin": [-2.0, bh + 1.8, -2.0], "size": [4.0, 0.9, 4.0], "uv": [0, 0]},
                            {"origin": [-1.2, bh + 2.4, -1.2], "size": [2.4, 1.5, 2.4], "uv": [32, 0]}
                        ]
                    },
                    {
                        "name": "liquid_core", "parent": "bottle_hull", "pivot": [0, 2, 0],
                        "cubes": [{"origin": [-hlw, 0.55, -hlw], "size": [lw, lh, lw], "uv": [0, 32]}]
                    }
                ]
            }]
        })

    write_json_nobom(pack_root / "animations" / "mifjpn_bottles.animation.json", {
        "format_version": "1.8.0",
        "animations": {
            "animation.mifjpn.bottle.first_person": {
                "loop": True,
                "bones": {"root_item": {"position": [1.5, -2.5, -1.5], "rotation": [12.0, -18.0, -8.0], "scale": 0.88}}
            },
            "animation.mifjpn.bottle.third_person": {
                "loop": True,
                "bones": {"root_item": {"position": [0.0, 1.5, -1.5], "rotation": [75.0, 0.0, 0.0], "scale": 0.78}}
            }
        }
    })

    for item_id, item_stem, mode, liq_col, em_lvl, seed in BOTTLE_SPECS:
        atlas_stem = f"bottle3d_{item_id}"
        synthesize_3d_atlas_pbr(ent_tex_dir, atlas_stem, liq_col, em_lvl, seed + 500, ominous=(mode == "ominous"))

        write_json_nobom(att_dir / f"{item_id}.attachable.json", {
            "format_version": "1.10.0",
            "minecraft:attachable": {
                "description": {
                    "identifier": f"minecraft:{item_id}",
                    "materials": {"default": "entity_alphablend", "enchanted": "entity_alphablend"},
                    "textures": {
                        "default": f"textures/entity/mifjpn_bottles/{atlas_stem}",
                        "enchanted": "textures/misc/enchanted_item_glint"
                    },
                    "geometry": {"default": geo_profiles[mode]["geo_id"]},
                    "animations": {
                        "fp_hold": "animation.mifjpn.bottle.first_person",
                        "tp_hold": "animation.mifjpn.bottle.third_person"
                    },
                    "scripts": {"animate": [{"fp_hold": "c.is_first_person"}, {"tp_hold": "!c.is_first_person"}]},
                    "render_controllers": ["controller.render.default"]
                }
            }
        })

def build_all_bottle_items_and_icon(pack_root: Path):
    items_dir = pack_root / "textures" / "items"
    for item_id, item_stem, mode, liq_col, em_lvl, seed in BOTTLE_SPECS:
        rgba, norm, mer = synthesize_bottle_2d_pbr(mode, liq_col, em_lvl, seed, res=128)
        save_pbr_triplet(items_dir, item_stem, rgba, norm, mer)

    overlay_empty = np.zeros((128, 128, 4), dtype=np.uint8)
    Image.fromarray(overlay_empty, mode="RGBA").save(items_dir / "potion_overlay.png", format="PNG", compress_level=5)

    res = 128
    yy, xx = np.meshgrid(np.linspace(-1.0, 1.0, res, dtype=np.float32), np.linspace(-1.0, 1.0, res, dtype=np.float32), indexing="ij")
    r = np.sqrt(xx * xx + yy * yy)
    bg = (
        np.array([0.06, 0.09, 0.16], np.float32) * (1.0 - np.clip(r * 0.60, 0.0, 0.72))[..., None]
        + np.array([0.14, 0.28, 0.48], np.float32) * np.exp(-(r ** 2) * 2.4)[..., None] * 0.55
    )
    border = ((np.abs(xx) > 0.92) | (np.abs(yy) > 0.92)) & ((np.abs(xx) < 0.97) & (np.abs(yy) < 0.97))
    bg = np.where(border[..., None], np.array([0.52, 0.78, 0.94], np.float32), bg)
    canvas = bg.copy()

    for fname, sz, ox, oy in [
        ("dragons_breath.png", 74, 2, 34),
        ("honey_bottle.png", 74, 52, 34),
        ("experience_bottle.png", 92, 18, 18),
    ]:
        im = Image.open(items_dir / fname).convert("RGBA").resize((sz, sz), Image.Resampling.LANCZOS)
        sp = np.array(im, dtype=np.float32) / 255.0
        sub = canvas[oy:oy + sz, ox:ox + sz]
        a = sp[..., 3:4]
        canvas[oy:oy + sz, ox:ox + sz] = sub * (1.0 - a) + sp[..., :3] * a

    u8 = np.concatenate([np.clip(np.rint(np.clip(canvas, 0.0, 1.0) * 255.0), 0, 255).astype(np.uint8), np.full((res, res, 1), 255, dtype=np.uint8)], axis=-1)
    Image.fromarray(u8, mode="RGBA").save(pack_root / "pack_icon.png", format="PNG", compress_level=5)
