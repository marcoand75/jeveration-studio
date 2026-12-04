"""The Gradio interface: engine control, the three requests, the gallery and the request log."""
import base64
import os
import time
from pathlib import Path

import numpy as np


def _b64(path):
    return base64.b64encode(Path(path).read_bytes()).decode()


def _entry_path(entry):
    from . import gallery as G
    return G.gallery_dir().parent / entry["file"]


def build():
    import gradio as gr
    import torch

    from . import gallery as G
    from .manager import get_manager
    from .paths import CLIP_DIR, GGUF_DIR, MODELS_DIR, TATITOK_DIR, WEIGHTS_DIR, human

    mgr = get_manager()

    def tab_engine():
        with gr.Tab("Motore"):
            gr.Markdown("### Ambiente")
            v = f"- torch `{torch.__version__}` · cuda `{torch.cuda.is_available()}`"
            if torch.cuda.is_available():
                v += f" — `{torch.cuda.get_device_name(0)}`"
            v += (f"\n- pesi: `{human(WEIGHTS_DIR)}` · gguf: `{human(GGUF_DIR)}` · modelli: `{human(MODELS_DIR)}`"
                  f"\n- TA-TiTok `{human(TATITOK_DIR)}` · CLIP `{human(CLIP_DIR)}`")
            gr.Textbox(value=v, interactive=False, lines=4, show_label=False)
            with gr.Row():
                with gr.Column(scale=1):
                    gr.Markdown("### Stato")
                    status = gr.JSON(label="engine", value=mgr.status())
                    catalog = gr.JSON(label="engines disponibili (file locali)", value=mgr.catalog())
                    with gr.Row():
                        kind = gr.Dropdown(choices=[("PyTorch (tutti i task)", "pytorch"),
                                                    ("GGUF Q4_K_M (t2i+dense)", "gguf")],
                                           value="pytorch", label="Engine")
                        device = gr.Dropdown(choices=["cuda", "cpu"],
                                            value="cuda" if torch.cuda.is_available() else "cpu", label="Device")
                        threads = gr.Slider(1, os.cpu_count() or 4, value=min(8, os.cpu_count() or 4), step=1,
                                            label="Thread llama.cpp (solo GGUF)")
                    with gr.Row():
                        go_load = gr.Button("Carica engine", variant="primary")
                        go_unload = gr.Button("Ferma (scarica)", variant="stop")
                        go_refresh = gr.Button("Aggiorna")
                    msg = gr.Markdown()
                    timer = gr.Timer(4)                                   # live statistics: engine, requests, VRAM

                def do_load(k, d, t):
                    try:
                        mgr.load_engine(k, device=d, threads=int(t))
                        out = f"engine {k} caricato in {mgr.engine.load_seconds:.1f}s su {mgr.engine.device}"
                    except Exception as e:
                        out = f"errore caricamento: {e}"
                    return out, mgr.status(), mgr.catalog()

                def do_unload():
                    mgr.unload_engine()
                    return "engine fermato", mgr.status(), mgr.catalog()

                go_load.click(do_load, [kind, device, threads], [msg, status, catalog])
                go_unload.click(do_unload, None, [msg, status, catalog])
                go_refresh.click(lambda: (mgr.status(), mgr.catalog()), None, [status, catalog])
                timer.tick(lambda: (mgr.status(), mgr.catalog()), None, [status, catalog])

    def tab_t2i():
        with gr.Tab("Text-to-image"):
            with gr.Row():
                with gr.Column(scale=1):
                    prompt = gr.Textbox(label="Prompt (inglese)", lines=3,
                                        value="A lone pine tree on a small island in a calm lake at dawn.")
                    seed = gr.Number(label="Seed", value=0, precision=0)
                    n = gr.Slider(1, 4, value=1, step=1, label="Immagini (seed, seed+1, ...)")
                    go = gr.Button("Genera", variant="primary")
                with gr.Column(scale=2):
                    out = gr.Gallery(label="Risultati", columns=2, height=512)
                    info = gr.Markdown()

            def gen(p, s, n):
                p = (p or "").strip()
                if not p:
                    raise gr.Error("inserisci un prompt")
                from PIL import Image
                from .gallery import save_image
                paths, notes = [], []
                for k in range(int(n)):
                    img, ms = mgr.generate("t2i", lambda e: e.text_to_image(p, seed=int(s) + k),
                                           f"{p[:60]} seed={int(s) + k}")
                    entry = save_image(Image.fromarray(img), {"kind": "t2i", "engine": mgr.kind, "prompt": p,
                                                              "seed": int(s) + k, "ms": round(ms)})
                    paths.append((_entry_path(entry), f"seed {int(s) + k} · {ms:.0f} ms"))
                    notes.append(f"seed {int(s) + k}: {ms:.0f} ms")
                return paths, " · ".join(notes)

            go.click(gen, [prompt, seed, n], [out, info])

    def tab_i2i():
        from jeveration import config as jc
        with gr.Tab("Image-to-image"):
            gr.Markdown("Richiede il motore **PyTorch**: il motore GGUF non include ancora image-to-image.")
            with gr.Row():
                with gr.Column(scale=1):
                    src = gr.Image(label="Immagine input", type="pil")
                    task = gr.Radio(list(jc.I2I_TASKS), value="hed", label="Task")
                    gr.Markdown("hed/depth: mappa o foto (spunta la casella). colorize: foto in bianco e nero. "
                                "anime/ghibli/watercolor: foto.")
                    caption = gr.Textbox(label="Caption dell'immagine voluta (hed/depth)")
                    from_photo = gr.Checkbox(label="L'input e' una foto: calcola edge/depth map (hed/depth)",
                                             value=False)
                    seed = gr.Number(label="Seed", value=0, precision=0)
                    go = gr.Button("Genera", variant="primary")
                with gr.Column(scale=2):
                    prepared = gr.Image(label="Input 512x512 letto dal modello", type="pil")
                    out = gr.Image(label="Risultato", type="pil")
                    info = gr.Markdown()

            def gen(image, t, cap, fp, s):
                if image is None:
                    raise gr.Error("carica un'immagine")
                from PIL import Image
                from jeveration.images import to_gray
                from .gallery import save_image
                from .images_util import pil_to_engine_source
                source = pil_to_engine_source(image)
                out_img, ms = mgr.generate("i2i", lambda e: e.image_to_image(source, t, caption=cap or "",
                                                                             from_photo=fp, seed=int(s)),
                                           f"{t} {cap[:40]}")
                pil_in = Image.fromarray(to_gray(source) if t == "colorize" else source)
                entry = save_image(Image.fromarray(out_img), {"kind": "i2i", "engine": mgr.kind, "task": t,
                                                              "prompt": cap, "seed": int(s), "ms": round(ms)})
                return pil_in, Image.fromarray(out_img), f"{t} · {ms:.0f} ms · gallery/{entry['id']}.png"

            go.click(gen, [src, task, caption, from_photo, seed], [prepared, out, info])

    def tab_dense():
        with gr.Tab("Dense prediction"):
            gr.Markdown("Segmentazione (13 classi NYUv2), profondita' in metri e normali. Scene interne, 4:3.")
            with gr.Row():
                with gr.Column(scale=1):
                    pic = gr.Image(label="Immagine", type="pil")
                    go = gr.Button("Predici", variant="primary")
                with gr.Column(scale=2):
                    seg = gr.Image(label="Segmentazione")
                    dep = gr.Image(label="Profondita' (vicino = chiaro)")
                    nor = gr.Image(label="Normali")
                info = gr.Markdown()

            def gen(image):
                if image is None:
                    raise gr.Error("carica un'immagine")
                arr = np.asarray(image.convert("RGB"), dtype=np.uint8)
                pred, ms = mgr.generate("dense", lambda e: e.dense_predict(arr))
                from jeveration import config as jc
                from jeveration.dense import depth_view, normal_view, seg_view
                from PIL import Image
                from .gallery import save_image
                ims = []
                for kind, view in (("seg", seg_view(pred["seg"], arr)),
                                   ("depth", depth_view(pred["depth"].astype(np.float32))),
                                   ("normal", normal_view(pred["normal"].astype(np.float32)))):
                    im = Image.fromarray(view.astype(np.uint8))
                    save_image(im, {"kind": f"dense-{kind}", "engine": mgr.kind, "ms": round(ms)})
                    ims.append(im)
                d = pred["depth"].astype(np.float32)
                classes = ", ".join(jc.NYU13[i] for i in sorted(set(pred["seg"].flatten().tolist())))
                return *ims, f"{ms:.0f} ms · depth {d.min():.2f}-{d.max():.2f} m · classi: {classes}"

            go.click(gen, [pic], [seg, dep, nor, info])

    def tab_gallery():
        with gr.Tab("Galleria"):
            with gr.Row():
                kindf = gr.Dropdown(choices=["tutti", "t2i", "i2i", "dense-seg", "dense-depth", "dense-normal"],
                                    value="tutti", label="Filtro")
                refresh = gr.Button("Aggiorna", variant="primary")
                clear = gr.Button("Svuota galleria", variant="stop")
            count = gr.Markdown()
            gal = gr.Gallery(label="Galleria", columns=4, height=640, object_fit="contain")

            def caption(i):
                bits = [i.get("time", ""), i.get("kind", "")]
                if i.get("prompt"):
                    bits.append(str(i["prompt"])[:70])
                if i.get("task"):
                    bits.append(str(i["task"]))
                if i.get("seed") is not None:
                    bits.append(f"seed {i['seed']}")
                if i.get("engine"):
                    bits.append(str(i["engine"]))
                if i.get("ms") is not None:
                    bits.append(f"{i['ms']} ms")
                return " · ".join(str(b) for b in bits if str(b))

            def rows(k):
                items = G.list_items(limit=120)
                if k != "tutti":
                    items = [i for i in items if i.get("kind") == k]
                return ([(_entry_path(i), caption(i)) for i in items]), f"{len(items)} immagini in gallery/"

            refresh.click(rows, [kindf], [gal, count])
            kindf.change(rows, [kindf], [gal, count])
            clear.click(lambda: (G.clear(), [], "0 immagini"), None, [gal, count])

    def tab_log():
        with gr.Tab("Richieste"):
            refresh = gr.Button("Aggiorna")
            df = gr.Dataframe(headers=["ora", "tipo", "esito", "ms", "dettaglio"], interactive=False, wrap=True)

            def rows():
                import pandas as pd
                r = mgr.log.rows[-200:]
                return pd.DataFrame(r if r else [["", "", "", "", ""]],
                                    columns=["time", "kind", "status", "ms", "detail"])

            refresh.click(rows, None, [df])

    with gr.Blocks(title="Jeveration Studio") as demo:
        gr.Markdown("# Jeveration Studio\n"
                    "Motore (carica/ferma), generazione text-to-image / image-to-image / dense prediction, galleria. "
                    "Pesi in `weights/`, modelli in `models/` (esclusi da git). Requisiti: GPU con circa 5 GB di VRAM liberi.")
        tab_engine()
        tab_t2i()
        tab_i2i()
        tab_dense()
        tab_gallery()
        tab_log()
    return demo


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    ap.add_argument("--share", action="store_true")
    a = ap.parse_args()
    from . import config as cfgmod
    cfg = cfgmod.get("server")
    build().queue().launch(server_name=a.host or cfg.get("ui_host", "127.0.0.1"),
                           server_port=a.port or int(cfg.get("ui_port", 7861)), share=a.share)


if __name__ == "__main__":
    main()