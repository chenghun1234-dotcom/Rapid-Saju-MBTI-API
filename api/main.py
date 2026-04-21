from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
import json
import os
import logging

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

try:
    from .templates import LANDING_PAGE_HTML
except ImportError:
    # 로컬 실행 환경에 따른 예외 처리
    from templates import LANDING_PAGE_HTML

app = FastAPI(
    title="OmniSaju & MBTI API",
    description="High-performance fortune-telling API using Static Logic & Sharded JSON Database.",
    version="1.0.1",
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS 설정 (외부 호출 허용)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 경로 설정
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")

# 실제 데이터 디렉토리 확인 로직 (Vercel vs Local 환경 대응)
PROJECT_ROOT = BASE_DIR
DATA_PATH = os.path.join(PROJECT_ROOT, "data")
SAJU_PATH = os.path.join(DATA_PATH, "saju")

def load_json(path):
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None

# MBTI 데이터 프리로드
mbti_db = load_json(os.path.join(DATA_PATH, "mbti_db.json")) or {}

def get_saju_from_shard(code: str):
    # 코드 유효성 검사
    if not code or "-" not in code:
        return None
    
    parts = code.split("-")
    shard_id = parts[0].upper()
    shard_path = os.path.join(SAJU_PATH, f"{shard_id}.json")
    
    shard_data = load_json(shard_path)
    if shard_data:
        return shard_data.get(code)
    return None

@app.get("/", response_class=HTMLResponse)
async def read_root():
    return LANDING_PAGE_HTML

@app.get("/api/saju")
async def get_saju(
    response: Response,
    code: str = Query(..., description="사주 팔자 조합 코드 (예: 'A1-B2-C1-D2')")
):
    result = get_saju_from_shard(code)
    if not result:
        logger.warning(f"Saju code not found: {code}")
        raise HTTPException(status_code=404, detail="해당 사주 조합 정보를 찾을 수 없습니다. 형식을 확인하세요 (예: A1-...)")
    
    response.headers["Cache-Control"] = "public, max-age=3600"
    return {"status": "success", "code": code, "data": result}

@app.get("/api/mbti")
async def get_mbti(
    response: Response,
    type: str = Query(..., description="MBTI 16가지 유형 (예: ENFP)")
):
    mbti_type = type.upper()
    result = mbti_db.get(mbti_type)
    
    if not result:
        logger.warning(f"Invalid MBTI type requested: {type}")
        raise HTTPException(status_code=404, detail="유효하지 않은 MBTI 유형입니다.")
    
    response.headers["Cache-Control"] = "public, max-age=86400"
    return {"status": "success", "type": mbti_type, "analysis": result}

@app.get("/health")
def health_check():
    return {"status": "alive", "version": "1.0.1", "db_status": "connected"}
