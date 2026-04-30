from fastapi import FastAPI, UploadFile, File, HTTPException, Request, Form
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from pathlib import Path
from datetime import datetime, timedelta, timezone
import shutil
import zipfile
import traceback
import sqlite3
import secrets

import jwt
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from sorter import sort_images

PROJECT_DIR = Path(__file__).resolve().parent
STATIC_DIR = PROJECT_DIR / "static"
UPLOAD_DIR = PROJECT_DIR / "uploads"
OUTPUT_DIR = PROJECT_DIR / "output"
ZIP_PATH = PROJECT_DIR / "sorted_images.zip"
DB_PATH = PROJECT_DIR / "users.db"

UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

app = FastAPI(title="AI Image Sorter")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

password_hash = PasswordHash.recommended()
SECRET_KEY = "CHANGE_THIS_TO_A_LONG_RANDOM_SECRET_" + secrets.token_urlsafe(32)
ALGORITHM = "HS256"
TOKEN_EXPIRE_MINUTES = 60 * 8
AUTH_COOKIE_NAME = "auth_token"


def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def create_user(username: str, password: str):
    conn = get_db_connection()
    try:
        hashed = password_hash.hash(password)
        conn.execute(
            "INSERT INTO users (username, password_hash) VALUES (?, ?)",
            (username, hashed),
        )
        conn.commit()
    finally:
        conn.close()


def get_user_by_username(username: str):
    conn = get_db_connection()
    try:
        row = conn.execute(
            "SELECT id, username, password_hash FROM users WHERE username = ?",
            (username,),
        ).fetchone()
        return row
    finally:
        conn.close()


def verify_user(username: str, password: str) -> bool:
    user = get_user_by_username(username)
    if not user:
        return False
    return password_hash.verify(password, user["password_hash"])


def create_access_token(username: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": username,
        "iat": now,
        "exp": now + timedelta(minutes=TOKEN_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def get_current_username_from_request(request: Request) -> str | None:
    token = request.cookies.get(AUTH_COOKIE_NAME)
    if not token:
        return None

    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username:
            return None
        return username
    except InvalidTokenError:
        return None


def require_auth(request: Request) -> str:
    username = get_current_username_from_request(request)
    if not username:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return username


def clean_directory(directory: Path) -> None:
    if directory.exists():
        shutil.rmtree(directory)
    directory.mkdir(parents=True, exist_ok=True)


def safe_join_upload_path(base: Path, relative_name: str) -> Path:
    rel_path = Path(relative_name)

    if rel_path.is_absolute():
        raise HTTPException(status_code=400, detail="Absolute file paths are not allowed.")

    cleaned_parts = []
    for part in rel_path.parts:
        if part in ("", ".", ".."):
            continue
        cleaned_parts.append(part)

    if not cleaned_parts:
        raise HTTPException(status_code=400, detail="Invalid uploaded file path.")

    final_path = base.joinpath(*cleaned_parts).resolve()
    base_resolved = base.resolve()

    if not str(final_path).startswith(str(base_resolved)):
        raise HTTPException(status_code=400, detail="Invalid upload path.")

    return final_path


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def root(request: Request):
    username = get_current_username_from_request(request)
    if not username:
        return RedirectResponse(url="/login", status_code=303)

    index_path = STATIC_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="static/index.html not found")
    return FileResponse(index_path, media_type="text/html")


@app.get("/login")
def login_page():
    login_path = STATIC_DIR / "login.html"
    if not login_path.exists():
        raise HTTPException(status_code=404, detail="static/login.html not found")
    return FileResponse(login_path, media_type="text/html")


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "static_exists": STATIC_DIR.exists(),
        "model_ready": (PROJECT_DIR / "animal_model.keras").exists(),
        "db_ready": DB_PATH.exists(),
    }


@app.get("/api/me")
def who_am_i(request: Request):
    username = get_current_username_from_request(request)
    if not username:
        raise HTTPException(status_code=401, detail="Not authenticated.")
    return {"username": username}


@app.post("/api/login")
def login(username: str = Form(...), password: str = Form(...)):
    if not verify_user(username, password):
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    token = create_access_token(username)
    response = JSONResponse({"message": "Login successful"})
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,  # set True when using HTTPS in production
        max_age=TOKEN_EXPIRE_MINUTES * 60,
    )
    return response


@app.post("/api/logout")
def logout():
    response = JSONResponse({"message": "Logged out"})
    response.delete_cookie(AUTH_COOKIE_NAME)
    return response


@app.post("/api/upload")
async def upload(request: Request, files: list[UploadFile] = File(...)):
    username = require_auth(request)

    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")



    from datetime import datetime

    project_name = f"project_{int(datetime.now().timestamp())}"

    session_dir = UPLOAD_DIR / username / project_name
    output_dir = OUTPUT_DIR / username / project_name

    session_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    saved_count = 0

    try:
        for file in files:
            filename = file.filename or ""
            lower_name = filename.lower()

            if not lower_name.endswith((".jpg", ".jpeg", ".png", ".bmp", ".webp")):
                continue

            file_path = safe_join_upload_path(session_dir, filename)
            file_path.parent.mkdir(parents=True, exist_ok=True)

            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)

            saved_count += 1

        if saved_count == 0:
            raise HTTPException(status_code=400, detail="No valid image files were uploaded.")

        output_folder = sort_images(str(session_dir), str(output_dir))
        conn = get_db_connection()
        try:
            conn.execute(
                "INSERT INTO projects (username, name, created_at) VALUES (?, ?, ?)",
                (username, project_name, datetime.now().isoformat())
            )
            conn.commit()
        finally:
            conn.close()

        return JSONResponse(
            content={
                "message": "Images sorted successfully",
                "status": "success",
                "project_name": project_name,
                "uploaded_count": saved_count,
                "output_folder": output_folder,
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error processing images: {str(e)}")

@app.get("/api/projects")
def list_projects(request: Request):
    username = require_auth(request)

    conn = get_db_connection()
    rows = conn.execute(
        "SELECT name, created_at FROM projects WHERE username = ? ORDER BY id DESC",
        (username,)
    ).fetchall()
    conn.close()

    return [dict(row) for row in rows]

@app.get("/api/download/{project_name}")
def download_project(project_name: str, request: Request):
    username = require_auth(request)

    try:
        project_path = OUTPUT_DIR / username / project_name

        if not project_path.exists():
            raise HTTPException(status_code=404, detail="Project not found.")

        has_files = any(path.is_file() for path in project_path.rglob("*"))
        if not has_files:
            raise HTTPException(status_code=400, detail="Project folder is empty.")

        zip_path = PROJECT_DIR / f"{username}_{project_name}.zip"

        if zip_path.exists():
            zip_path.unlink()

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zipf:
            for file_path in project_path.rglob("*"):
                if file_path.is_file():
                    arcname = file_path.relative_to(project_path)
                    zipf.write(file_path, arcname)

        return FileResponse(
            zip_path,
            media_type="application/zip",
            filename=f"{project_name}.zip",
        )

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating download: {str(e)}")

# One-time helper route: create first admin user.
# Remove or lock this down after you've created your account.
@app.post("/api/create-first-user")
def create_first_user(username: str = Form(...), password: str = Form(...)):
    conn = get_db_connection()
    try:
        count = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
    finally:
        conn.close()

    if count > 0:
        raise HTTPException(status_code=403, detail="A user already exists.")

    create_user(username, password)
    return {"message": "First user created successfully."}


if not STATIC_DIR.exists():
    print(f"Warning: static folder not found at {STATIC_DIR}")
else:
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.post("/api/signup")
def signup(username: str = Form(...), password: str = Form(...)):
    username = username.strip()

    if len(username) < 3:
        raise HTTPException(status_code=400, detail="Username must be at least 3 characters.")

    if len(password) < 6:
        raise HTTPException(status_code=400, detail="Password must be at least 6 characters.")

    existing_user = get_user_by_username(username)
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists.")

    create_user(username, password)

    return {"message": "Account created successfully."}

@app.post("/api/rename-project")
def rename_project(
    request: Request,
    old_name: str = Form(...),
    new_name: str = Form(...)
):
    username = require_auth(request)

    # Paths
    old_path = OUTPUT_DIR / username / old_name
    new_path = OUTPUT_DIR / username / new_name

    if not old_path.exists():
        raise HTTPException(status_code=404, detail="Project not found.")

    if new_path.exists():
        raise HTTPException(status_code=400, detail="New name already exists.")

    # Rename folder
    old_path.rename(new_path)

    # Update DB
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE projects SET name = ? WHERE username = ? AND name = ?",
            (new_name, username, old_name)
        )
        conn.commit()
    finally:
        conn.close()

    return {"message": "Project renamed successfully."}