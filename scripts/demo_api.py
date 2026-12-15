"""Render actual synthetic API results and evaluation metrics for a reproducible demo."""
import os
import tempfile
from pathlib import Path
import json
import subprocess
from PIL import Image,ImageDraw,ImageFont
from fastapi.testclient import TestClient
from app.main import app
from app.learning import train

ROOT=Path(__file__).resolve().parent.parent
OUTPUT=ROOT/"docs/media"
OUTPUT.mkdir(exist_ok=True)
font=ImageFont.truetype("DejaVuSans.ttf",18)
titlefont=ImageFont.truetype("DejaVuSans-Bold.ttf",25)
small=ImageFont.truetype("DejaVuSans.ttf",14)


def frame(number,title,subtitle,lines,path):
    image=Image.new("RGB",(800,450),"#111923")
    draw=ImageDraw.Draw(image)
    draw.rounded_rectangle((20,20,780,430),radius=16,fill="#192737",outline="#304358",width=2)
    draw.text((42,40),"PHISHGUARD-AI  ·  EXECUTED API WALKTHROUGH",font=small,fill="#61ded1")
    draw.text((42,74),title,font=titlefont,fill="#e7edf4")
    draw.text((42,115),subtitle,font=small,fill="#aabace")
    for i,line in enumerate(lines):
        draw.text((42,152+i*35),line,font=font,fill="#e7edf4")
    draw.text((42,398),f"Step {number}/4 · Synthetic inputs only · Output captured from local API",font=small,fill="#aabace")
    image.save(path,optimize=True)


with tempfile.TemporaryDirectory() as tmp:
    os.environ["PHISHGUARD_READER_TOKEN"]="r"*32
    os.environ["PHISHGUARD_ANALYST_TOKEN"]="a"*32
    os.environ["PHISHGUARD_SQLITE_PATH"]=str(Path(tmp)/"demo.sqlite")
    os.environ.pop("PHISHGUARD_DATABASE_URL",None)
    client=TestClient(app,headers={"Authorization":"Bearer "+"a"*32})
    def request(method,path,**kwargs):
        response=client.request(method,path,**kwargs)
        response.raise_for_status()
        return response.json()
    ready=request("GET","/ready")
    case=request("POST","/api/v1/cases",json={"kind":"url","value":"http://127.0.0.1:8080/resource"})
    alerts=request("GET","/api/v1/alerts")["alerts"]
    decision=request("POST",f"/api/v1/cases/{case['id']}/decision",
                     json={"version":1,"action":"reviewed","reason":"confirmed"})
    ack=request("POST",f"/api/v1/alerts/{case['id']}/acknowledge")
    summary=request("GET","/api/v1/report")
    assert ready["status"]=="ready" and case["score"]==45 and len(alerts)==1
    assert decision["status"]=="reviewed" and ack["acknowledged_at"] and summary["total_cases"]==1
    steps=[
        ("Start the local backend","GET /health and GET /ready",["Health: "+request("GET","/health")["status"],"Database: "+ready["status"],"Authentication: analyst scope"]),
        ("Inspect a synthetic URL","POST /api/v1/cases",[f"Priority: {case['priority']}   |   Score: {case['score']}/100"]+[s["reason"]+f" (+{s['points']})" for s in case["signals"]]),
        ("Review and acknowledge","POST case decision and alert acknowledgment",[f"Created local alerts: {len(alerts)}",f"Decision: {decision['status']} · version {decision['version']}","Alert: acknowledged"]),
        ("Report the outcome","GET /api/v1/report",[f"Total cases: {summary['total_cases']}",f"Total alerts: {summary['total_alerts']}",f"Unacknowledged alerts: {summary['unacknowledged_alerts']}"])
    ]
    for number,(title,subtitle,lines) in enumerate(steps,1):
        frame(number,title,subtitle,lines,Path(tmp)/f"step-{number}.png")
    # Single real-result illustration; video uses the same captured steps.
    (OUTPUT/"api-review.png").write_bytes((Path(tmp)/"step-2.png").read_bytes())
    concat=Path(tmp)/"frames.txt"
    concat.write_text("".join(f"file 'step-{i}.png'\nduration 3\n" for i in range(1,5))+"file 'step-4.png'\n")
    subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(concat),
                    "-vf","fps=12,scale=640:360","-c:v","libx264","-pix_fmt","yuv420p","-crf","29",
                    "-movflags","+faststart",str(OUTPUT/"api-walkthrough.mp4")],check=True)
    _,evaluation=train()
    (OUTPUT/"evaluation.json").write_text(json.dumps(evaluation,indent=2,allow_nan=False)+"\n")
    # Chart uses computed holdout metrics, avoiding decorative or invented figures.
    rows=[("Heuristic",evaluation["baseline"]["f1"],evaluation["baseline"]["roc_auc"]),
          ("Logistic ML",evaluation["ml"]["f1"],evaluation["ml"]["roc_auc"]),
          ("Without language",evaluation["without_language"]["f1"],evaluation["without_language"]["roc_auc"])]
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="320" viewBox="0 0 800 320">',
         '<rect width="800" height="320" rx="16" fill="#192737"/>',
         '<g font-family="sans-serif" fill="#e7edf4"><text x="30" y="38" font-size="22">Synthetic holdout evaluation · seed 42</text>',
         '<text x="30" y="62" font-size="14" fill="#aabace">F1 (teal) and ROC AUC (blue), range 0–1; not real-world accuracy.</text>']
    for i,(name,f1,auc) in enumerate(rows):
        y=90+i*66
        svg.append(f'<text x="30" y="{y+20}" font-size="16">{name}</text>')
        for j,(v,color) in enumerate(((f1,"#61ded1"),(auc,"#79a8ef"))):
            dy=y+j*24
            svg.append(f'<rect x="210" y="{dy}" height="17" width="{v*480:.1f}" rx="4" fill="{color}"/><text x="{218+v*480:.1f}" y="{dy+14}" font-size="14">{v:.3f}</text>')
    svg.append("</g></svg>")
    (OUTPUT/"evaluation.svg").write_text("\n".join(svg)+"\n")
    print("Executed API demo and generated verified result media.")
