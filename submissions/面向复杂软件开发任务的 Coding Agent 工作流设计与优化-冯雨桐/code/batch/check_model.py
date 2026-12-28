"""Check the experiment's DSH tool loop and gateway model receipts before dispatch."""
import json
import os
import secrets
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"pilot"))
from deepseek_harness import DeepSeekHarness
from runtime import MODEL, ROOT, MAX_PER_CALL, PROVIDER, Meter, launcher, save


def receipt_matches(returned):
    if MODEL == "deepseek-v4.1-flash" and returned == "deepseek/deepseek-flash":
        return True
    return (returned or "").removeprefix("kiro-") == MODEL


def check():
    folder = ROOT/"batch/run"
    folder.mkdir(parents=True, exist_ok=True)
    meter = Meter((ROOT/".gateway-key").read_text().strip(), "https://llmapi.bilibili.co/v1",
                  folder/"model-check-requests.json")
    try:
        with tempfile.TemporaryDirectory(dir="/private/tmp",prefix="sse-model-check-") as tmp:
            base = Path(tmp)
            workspace = base/"workspace"
            workspace.mkdir()
            control = base/"dsh"
            control.mkdir()
            nonce = secrets.token_hex(8)
            (workspace/"challenge.txt").write_text(nonce)
            exe, home, env = launcher(control, workspace, meter)
            with DeepSeekHarness(profile="sdk-minimal",model=MODEL,provider=PROVIDER,
                    reasoning_effort="high",max_tokens=MAX_PER_CALL,dsh_bin=str(exe),dsh_home=str(home),
                    cwd=str(workspace),base_url=f"http://127.0.0.1:{meter.port}/v1",api_key=meter.secret,
                    env=env) as client:
                result = client.run("Use the bash tool to copy challenge.txt to verified.txt. "
                                    "Read the value and reply with it.",session_id="verify")
            issued = [r for r in meter.rows if r.get("status")==200]
            returned_models = sorted({r.get("response_model","") for r in issued})
            tools = [e["data"]["name"] for e in result.events if e.get("type")=="tool/call"]
            ok = ((workspace/"verified.txt").is_file() and (workspace/"verified.txt").read_text()==nonce
                  and nonce in (result.final_response or "") and result.finish_reason=="completed"
                  and bool(tools) and len(issued)>=2 and all(
                      r.get("model")==MODEL and r.get("effort")=="high"
                      and receipt_matches(r.get("response_model"))
                      for r in issued))
            receipt = dict(requested_model=MODEL,returned_models=returned_models,finish=result.finish_reason,
                           tool_calls=tools,requests=len(issued),tool_roundtrip=ok)
            save(folder/"model-check.json",receipt)
            print(json.dumps(receipt),flush=True)
            if not ok:
                raise RuntimeError("DSH model check failed")
    finally:
        meter.close()


if __name__=="__main__":
    check()
