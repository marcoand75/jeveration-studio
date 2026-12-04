"""The Setup launcher (Gradio): every requirement as a green/red tick, and the actions that fix them."""
import threading
import time

import gradio as gr

from . import paths as P
from .config import load

ACTION_LABELS = {
    "create_venv": "Create the virtual environment (.venv, Python 3.12)",
    "install_requirements": "Install the Python requirements (torch CUDA + Jeveration + studio) — ~4 GB download",
    "download_models": "Download the weights and models (weights/, models/)",
    "build_llama_cpp": "Build llama.cpp and the Jeveration helper (needs cmake + MSVC + CUDA)",
}


def build():
    cfg = load()

    def table():
        from .setup_checks import checks
        rows = [(r["name"], "OK" if r["ok"] else "MISSING", r["detail"]) for r in checks()]
        ready = sum(1 for r in checks() if r["ok"])
        return rows, f"{ready}/{len(rows)} ready — last check {time.strftime('%H:%M:%S')}"

    def sysinfo():
        import platform
        import psutil
        import torch
        vm, fs = psutil.virtual_memory(), psutil.disk_usage(str(P.ROOT))
        lines = [f"- OS: {platform.system()} {platform.release()} ({platform.machine()})",
                 f"- CPU: {psutil.cpu_count()} logical cores",
                 f"- RAM: {vm.total / 2**30:.0f} GB total / {vm.available / 2**30:.0f} GB available",
                 f"- Disk free: {fs.free / 2**30:.0f} GB (about 17 GB for running the released model, "
                 f"about 26 GB with the PyTorch engine)"]
        if torch.cuda.is_available():
            p = torch.cuda.get_device_properties(0)
            lines.append(f"- GPU: {p.name} — {p.total_memory / 2**30:.1f} GB VRAM, compute capability {p.major}.{p.minor}")
        else:
            lines.append("- GPU: not visible to PyTorch (install the CUDA wheel, then re-check)")
        return "\n".join(lines)

    def _read_toml():
        return (P.ROOT / "studio.toml").read_text(encoding="utf-8")

    with gr.Blocks(title="Jeveration Studio — Setup") as demo:
        gr.Markdown("# Jeveration Studio — Setup\n"
                    "Every requirement of this machine with a green tick, and the actions that fix the red ones. "
                    "Memory and disk numbers for *running* the released model are in the System panel; "
                    "rebuilding the model from scratch is optional and much heavier (see README).")
        with gr.Row():
            with gr.Column(scale=2):
                count = gr.Markdown()
                tbl = gr.Dataframe(headers=["requirement", "status", "detail"], label="checks",
                                   interactive=False, wrap=True, value=table()[0])
                recheck = gr.Button("Check again", variant="primary")
            with gr.Column(scale=1):
                gr.Markdown("### System (runtime of the released model)")
                gr.Markdown(sysinfo())
        recheck.click(lambda: (table()[0], table()[1]), None, [tbl, count])
        demo.load(lambda: (table()[0], table()[1]), None, [tbl, count])

        gr.Markdown("### Actions\nRun one at a time: the log streams below and the checklist refreshes when it finishes.")
        choice = gr.Radio(list(ACTION_LABELS.values()), value=list(ACTION_LABELS.values())[0], label="action")
        with_backbone = gr.Checkbox(label="download also the Qwen3.5-4B PyTorch backbone (8.7 GB; needed for dense "
                                          "prediction and for the PyTorch engine)", value=True)
        go = gr.Button("Run", variant="primary")
        state = {"buffer": None, "done": None}
        logbox = gr.Textbox(label="log", lines=10, max_lines=200, interactive=False)
        ticker = gr.Timer(1.0, active=False)

        def handle(choice_text, backbone):
            from .setup_checks import ACTIONS, run_action
            name = next(k for k, v in ACTION_LABELS.items() if v == choice_text)
            buffer, done = [], threading.Event()
            kw = {"with_backbone": bool(backbone)} if name == "download_models" else {}

            def sink(line):
                buffer.append(line.rstrip("\n"))

            def work():
                try:
                    run_action(name, on_log=sink, **kw).join()
                finally:
                    done.set()

            threading.Thread(target=work, daemon=True).start()
            state["buffer"], state["done"] = buffer, done
            return "\n".join(buffer) or "starting...", gr.Timer(1.0, active=True), table()[0]

        def poll():
            b, d = state.get("buffer"), state.get("done")
            text = "\n".join(b) if b else ""
            return text, gr.Timer(1.0, active=not (d and d.is_set()))

        go.click(handle, [choice, with_backbone], [logbox, ticker, tbl], api_name="/handle")
        ticker.tick(poll, None, [logbox, ticker], api_name="/poll")
        ticker.tick(lambda: table()[0], None, [tbl], api_name="/table")

        gr.Markdown("### Settings (`studio.toml`)")
        toml = gr.Code(label="studio.toml", lines=8, value=_read_toml())
        save = gr.Button("Save settings")
        saved = gr.Markdown()

        def save_toml(text):
            (P.ROOT / "studio.toml").write_text(text, encoding="utf-8")
            return f"saved {time.strftime('%H:%M:%S')} — the change applies to the next start of the UI/API"

        save.click(save_toml, [toml], [saved], api_name="/save_toml")
    return demo


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=None)
    ap.add_argument("--port", type=int, default=None)
    a = ap.parse_args()
    cfg = load()
    build().queue().launch(server_name=a.host or cfg["server"].get("setup_host", "127.0.0.1"),
                           server_port=a.port or cfg["server"].get("setup_port", 7862))


if __name__ == "__main__":
    main()