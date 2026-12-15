"""PhishGuard-AI local research API; submitted content is neither persisted nor echoed."""
from fastapi import FastAPI, HTTPException, Response, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, SecretStr
from app.features import InvalidURL, url_features
from app.auth import identity, analyst_only
from app.message import InvalidMessage, inspect_message

app = FastAPI(title="PhishGuard-AI",version="1.0.0")
MAX_BODY = 512 * 1024
DISCLAIMER = "Offline structural features, not a phishing verdict or probability."


class BoundedRequests:
    """Enforce an actual byte count before JSON parsing, including chunked bodies."""
    def __init__(self,app):
        self.app=app

    async def __call__(self,scope,receive,send):
        if scope["type"] != "http":
            return await self.app(scope,receive,send)
        async def safe_send(message):
            if message["type"] == "http.response.start":
                headers = [(k,v) for k,v in message.get("headers",[]) if k.lower() not in
                           {b"cache-control",b"x-content-type-options",b"referrer-policy"}]
                headers.extend([(b"cache-control",b"no-store"),(b"x-content-type-options",b"nosniff"),
                                (b"referrer-policy",b"no-referrer")])
                message = {**message,"headers":headers}
            await send(message)
        body=bytearray()
        lengths=[v for k,v in scope.get("headers",[]) if k.lower()==b"content-length"]
        if lengths and (len(lengths)!=1 or not lengths[0].isdigit() or len(lengths[0])>12):
            return await JSONResponse({"detail":"Invalid Content-Length"},status_code=400)(scope,receive,safe_send)
        if lengths and int(lengths[0])>MAX_BODY:
            return await JSONResponse({"detail":"Request body too large"},status_code=413)(scope,receive,safe_send)
        while True:
            message=await receive()
            if message["type"]=="http.disconnect":
                return
            chunk=message.get("body",b"")
            if len(body)+len(chunk)>MAX_BODY:
                return await JSONResponse({"detail":"Request body too large"},status_code=413)(scope,receive,safe_send)
            body.extend(chunk)
            if not message.get("more_body",False):
                break
        if lengths and int(lengths[0])!=len(body):
            return await JSONResponse({"detail":"Invalid Content-Length"},status_code=400)(scope,receive,safe_send)
        delivered=False
        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered=True
            return {"type":"http.request","body":bytes(body),"more_body":False}
        await self.app(scope,replay,safe_send)


app.add_middleware(BoundedRequests)


class URLInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    url:SecretStr


class MessageInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    message:SecretStr


class URLFeatures(BaseModel):
    length:int
    https:bool
    ip_literal:bool
    userinfo_present:bool
    nondefault_port:bool
    host_labels:int
    internationalized_host:bool
    path_segments:int
    query_present:bool
    fragment_present:bool
    encoded_sequences:int


class URLAnalysis(BaseModel):
    features:URLFeatures
    disclaimer:str=DISCLAIMER


class LanguageCounts(BaseModel):
    word_count:int
    urgency_terms:int
    account_terms:int
    exclamation_count:int


class MessageAnalysis(BaseModel):
    mime_parts:int
    attachment_count:int
    sender_domain_present:bool
    reply_to_domain_present:bool
    reply_to_domain_mismatch:bool
    has_subject:bool
    link_count:int
    links_truncated:bool
    url_features:list[URLFeatures]
    language:LanguageCounts
    disclaimer:str=DISCLAIMER


@app.exception_handler(RequestValidationError)
async def invalid_request(request,exc):
    return JSONResponse({"detail":"Request validation failed"},status_code=422)


@app.get("/health")
def health():
    return {"status":"ok","version":app.version}


@app.post("/api/v1/inspect/url",response_model=URLAnalysis,dependencies=[Depends(identity)])
def inspect_url(payload:URLInput):
    try:
        return {"features":url_features(payload.url.get_secret_value())}
    except InvalidURL:
        raise HTTPException(422,"Invalid or unsupported URL.") from None


@app.post("/api/v1/inspect/message",response_model=MessageAnalysis,dependencies=[Depends(identity)])
def inspect_email(payload:MessageInput):
    try:
        return inspect_message(payload.message.get_secret_value())
    except InvalidMessage:
        raise HTTPException(422,"Invalid or over-budget message.") from None


class ReviewSignal(BaseModel):
    reason: str
    points: int


class ReviewResult(BaseModel):
    score: int
    signals: list[ReviewSignal]
    priority: str
    disclaimer: str


@app.post("/api/v1/review/url", response_model=ReviewResult,dependencies=[Depends(identity)])
def review_url(payload: URLInput):
    from app.baseline import review
    try:
        return review(url=payload.url.get_secret_value())
    except InvalidURL:
        raise HTTPException(422, "Invalid or unsupported URL.") from None


@app.post("/api/v1/review/message", response_model=ReviewResult,dependencies=[Depends(identity)])
def review_message(payload: MessageInput):
    from app.baseline import review
    try:
        return review(message=payload.message.get_secret_value())
    except InvalidMessage:
        raise HTTPException(422, "Invalid or over-budget message.") from None


@app.get("/api/v1/session")
def session(role: str = Depends(identity)):
    return {"role":role}


from app.storage import configured_store, StorageUnavailable
from typing import Literal
from uuid import UUID
from fastapi import Query


def case_store():
    try:
        return configured_store()
    except StorageUnavailable:
        raise HTTPException(503,"Case storage unavailable.") from None


@app.exception_handler(StorageUnavailable)
async def storage_error(request, exc):
    return JSONResponse({"detail":"Case storage unavailable."},status_code=503)


class CaseInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    kind:Literal["url","message"]
    value:SecretStr


@app.post("/api/v1/cases",status_code=201,dependencies=[Depends(analyst_only)])
def create_case(payload:CaseInput):
    from app.baseline import review
    try:
        result=review(**{payload.kind:payload.value.get_secret_value()})
    except (InvalidURL,InvalidMessage):
        raise HTTPException(422,"Invalid or over-budget input.") from None
    return case_store().create(payload.kind,result)


@app.get("/api/v1/cases",dependencies=[Depends(identity)])
def list_cases(limit:int=Query(50,ge=1,le=100)):
    return {"cases":case_store().list(limit)}


@app.get("/api/v1/cases/{case_id}",dependencies=[Depends(identity)])
def get_case(case_id:UUID):
    result=case_store().get(str(case_id))
    if result is None:
        raise HTTPException(404,"Case not found.")
    return result


from app.storage import CaseConflict
from pydantic import Field


class DecisionInput(BaseModel):
    model_config=ConfigDict(extra="forbid")
    version:int=Field(ge=1,le=100000)
    action:Literal["reviewed","dismissed"]
    reason:Literal["confirmed","false_positive","inconclusive"]


@app.post("/api/v1/cases/{case_id}/decision",dependencies=[Depends(analyst_only)])
def decide_case(case_id:UUID,payload:DecisionInput):
    try:
        result=case_store().decide(str(case_id),payload.version,payload.action,payload.reason)
    except ValueError:
        raise HTTPException(422,"Invalid decision.") from None
    except CaseConflict:
        raise HTTPException(409,"Case changed; refresh before reviewing.") from None
    if result is None:
        raise HTTPException(404,"Case not found.")
    return result


@app.get("/api/v1/cases/{case_id}/history",dependencies=[Depends(identity)])
def case_history(case_id:UUID):
    result=case_store().history(str(case_id))
    if result is None:
        raise HTTPException(404,"Case not found.")
    return {"events":result}


from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

WEB = Path(__file__).parent / "web"
app.mount("/assets",StaticFiles(directory=WEB),name="assets")


@app.get("/",include_in_schema=False)
def dashboard():
    return FileResponse(WEB / "index.html",headers={
        "Content-Security-Policy":"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
        "X-Frame-Options":"DENY"
    })


@app.get("/api/v1/alerts",dependencies=[Depends(identity)])
def get_alerts(limit:int=Query(50,ge=1,le=100)):
    return {"alerts":case_store().alerts(limit)}


@app.post("/api/v1/alerts/{case_id}/acknowledge",dependencies=[Depends(analyst_only)])
def acknowledge_alert(case_id:UUID):
    result=case_store().acknowledge(str(case_id))
    if result is None:
        raise HTTPException(404,"Alert not found.")
    return result


@app.get("/api/v1/report",dependencies=[Depends(identity)])
def aggregate_report():
    return case_store().report()


@app.get("/api/v1/report.csv",dependencies=[Depends(identity)])
def download_report():
    from app.reporting import report_csv
    return Response(report_csv(case_store().report()),media_type="text/csv",
                    headers={"Content-Disposition":'attachment; filename="phishguard-summary.csv"'})


@app.get("/ready")
def readiness():
    store=case_store()
    with store.connection() as conn:
        store.execute(conn,"SELECT 1").fetchone()
    return {"status":"ready"}


from app.model_service import predict, ModelUnavailable


@app.exception_handler(ModelUnavailable)
async def model_unavailable(request,exc):
    return JSONResponse({"detail":"Research model unavailable."},status_code=503)


@app.post("/api/v1/ml/url",dependencies=[Depends(identity)])
def predict_url(payload:URLInput):
    try:
        return predict(url=payload.url.get_secret_value())
    except InvalidURL:
        raise HTTPException(422,"Invalid or unsupported URL.") from None


@app.post("/api/v1/ml/message",dependencies=[Depends(identity)])
def predict_message(payload:MessageInput):
    try:
        return predict(message=payload.message.get_secret_value())
    except InvalidMessage:
        raise HTTPException(422,"Invalid or over-budget message.") from None
