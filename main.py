from datetime import date
import os
import bcrypt
from dotenv import load_dotenv
from fastapi import Cookie, Depends, Form, Request, Response, FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import (
    Book,
    Question,
    ScheduleCommand,
    SessionLocal,
    Student,
    User,
    WrongQuestionPool,
)

load_dotenv()

ADMIN_USER = os.getenv("ADMIN_USER")
ADMIN_PASS = os.getenv("ADMIN_PASS")

if not ADMIN_USER or not ADMIN_PASS:
  raise ValueError(
      "KRİTİK HATA: .env dosyasında ADMIN_USER veya ADMIN_PASS tanımlanmamış!"
  )

app = FastAPI(title="Öğrenci ve Ödev Takip Sistemi")
templates = Jinja2Templates(directory="templates")


def get_db():
  db = SessionLocal()
  try:
    yield db
  finally:
    db.close()


@app.on_event("startup")
def startup_event():
  db = SessionLocal()
  try:
    admin = db.query(User).filter_by(username=ADMIN_USER).first()
    if not admin:
      salt = bcrypt.gensalt()
      hashed_password = bcrypt.hashpw(ADMIN_PASS.encode("utf-8"), salt).decode(
          "utf-8"
      )
      db.add(
          User(username=ADMIN_USER, password=hashed_password, role="admin")
      )
      db.commit()
      print("Varsayılan Güvenli Admin (.env gizli dosyasından) oluşturuldu!")
  finally:
    db.close()


# 1. ANA SAYFA (Linke her tıklandığında eski çerezi siler ve şifre ekranını açar)
@app.get("/", response_class=HTMLResponse)
def root(request: Request):
  resp = templates.TemplateResponse(request, "login.html", {})
  resp.delete_cookie(key="username")  # Her girişte hafızayı sıfırlar
  return resp


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
  return templates.TemplateResponse(request, "login.html", {})


@app.post("/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
  clean_user = username.strip()
  clean_pass = password.strip()

  user = db.query(User).filter(User.username == clean_user).first()

  if user and bcrypt.checkpw(
      clean_pass.encode("utf-8"), user.password.encode("utf-8")
  ):
    print(f"BAŞARILI GİRİŞ: {user.username} (Rol: {user.role})")
    resp = RedirectResponse(url="/dashboard", status_code=303)
    resp.set_cookie(key="username", value=user.username, httponly=True)
    return resp

  print("GİRİŞ BAŞARISIZ: Kullanıcı veya şifre hatalı!")
  return RedirectResponse(url="/login?error=1", status_code=303)


@app.get("/logout")
def logout():
  resp = RedirectResponse(url="/", status_code=303)
  resp.delete_cookie(key="username")
  return resp


# 2. İÇERİK PANELİ (Şifre doğru girildikten sonra açılan yer)
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    error: str = None,  # URL'den gelen hata kodunu yakalıyoruz
    username: str = Cookie(None),
    db: Session = Depends(get_db),
):
  if not username:
    return RedirectResponse(url="/", status_code=303)

  logged_in_user = db.query(User).filter_by(username=username).first()
  if not logged_in_user:
    return RedirectResponse(url="/", status_code=303)

  current_role = logged_in_user.role

  return templates.TemplateResponse(
      request,
      "index.html",
      {
          "students": db.query(Student).all(),
          "books": db.query(Book).all(),
          "questions": db.query(Question).all(),
          "users": db.query(User).all(),
          "wrong_pools": db.query(WrongQuestionPool)
          .filter_by(is_active=True)
          .all(),
          "commands": db.query(ScheduleCommand).all(),
          "selected_student": None,
          "test_result": None,
          "current_user": username,
          "current_role": current_role,
          "error": error,  # Hatayı HTML şablonuna gönderiyoruz
      },
  )


@app.get("/student/{student_id}", response_class=HTMLResponse)
def student_detail(
    request: Request,
    student_id: int,
    username: str = Cookie(None),
    db: Session = Depends(get_db),
):
  if not username:
    return RedirectResponse(url="/", status_code=303)

  logged_in_user = db.query(User).filter_by(username=username).first()
  if not logged_in_user:
    return RedirectResponse(url="/", status_code=303)

  current_role = logged_in_user.role
  selected_student = db.query(Student).filter_by(id=student_id).first()

  return templates.TemplateResponse(
      request,
      "index.html",
      {
          "students": db.query(Student).all(),
          "books": db.query(Book).all(),
          "questions": db.query(Question).all(),
          "users": db.query(User).all(),
          "wrong_pools": db.query(WrongQuestionPool)
          .filter_by(is_active=True)
          .all(),
          "commands": db.query(ScheduleCommand).all(),
          "selected_student": selected_student,
          "student_wrongs": db.query(WrongQuestionPool)
          .filter_by(student_id=student_id, is_active=True)
          .all(),
          "student_commands": db.query(ScheduleCommand)
          .filter_by(student_id=student_id)
          .all(),
          "test_result": None,
          "current_user": username,
          "current_role": current_role,
      },
  )


@app.post("/add_user")
def add_user(
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db),
    username_cookie: str = Cookie(
        None, alias="username"
    ),  # <-- Çerezi doğru adla okuyoruz
):
  # Yetki kontrolü
  admin_check = db.query(User).filter_by(username=username_cookie).first()
  if not admin_check or admin_check.role != "admin":
    return RedirectResponse(url="/dashboard", status_code=303)

  clean_user = username.strip()
  clean_pass = password.strip()
  clean_role = role.strip()

  # Kurallar: 3 karakterden kısaysa hata ile yönlendir
  if (
      len(clean_user) < 3
      or len(clean_pass) < 3
      or clean_role not in ["admin", "teacher", "parent"]
  ):
    return RedirectResponse(
        url="/dashboard?error=invalid_input", status_code=303
    )

  try:
    existing = db.query(User).filter_by(username=clean_user).first()
    if not existing:
      salt = bcrypt.gensalt()
      hashed_pass = bcrypt.hashpw(clean_pass.encode("utf-8"), salt).decode(
          "utf-8"
      )
      new_user = User(username=clean_user, password=hashed_pass, role=clean_role)
      db.add(new_user)
      db.commit()
  except Exception as e:
    db.rollback()
    print(f"KAYIT HATASI: {e}")

  return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/add_student")
def add_student(
    full_name: str = Form(...),
    db: Session = Depends(get_db),
    username_cookie: str = Cookie(
        None, alias="username"
    ),  # <-- Çerezi doğru adla okuyoruz
):
  admin_check = db.query(User).filter_by(username=username_cookie).first()
  if not admin_check or admin_check.role != "admin":
    return RedirectResponse(url="/dashboard", status_code=303)

  clean_name = full_name.strip()

  # 2 karakterden kısaysa hata ile yönlendir
  if len(clean_name) < 2:
    return RedirectResponse(
        url="/dashboard?error=invalid_student", status_code=303
    )

  db.add(Student(full_name=clean_name))
  db.commit()
  return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/delete_student/{student_id}")
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    cookie_user: str = Cookie(None),
):
  admin_check = db.query(User).filter_by(username=cookie_user).first()
  if not admin_check or admin_check.role != "admin":
    return RedirectResponse(url="/dashboard", status_code=303)

  student = db.query(Student).filter_by(id=student_id).first()
  if student:
    db.delete(student)
    db.commit()
  return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/add_book")
def add_book(
    title: str = Form(...),
    subject: str = Form(...),
    db: Session = Depends(get_db),
    cookie_user: str = Cookie(None),
):
  user_check = db.query(User).filter_by(username=cookie_user).first()
  if not user_check or user_check.role not in ["admin", "teacher"]:
    return RedirectResponse(url="/dashboard", status_code=303)

  db.add(Book(title=title, subject=subject))
  db.commit()
  return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/add_question")
def add_question(
    book_id: int = Form(...),
    unit_name: str = Form(...),
    outcome_code: str = Form(...),
    answer_key: str = Form(...),
    db: Session = Depends(get_db),
    cookie_user: str = Cookie(None),
):
  user_check = db.query(User).filter_by(username=cookie_user).first()
  if not user_check or user_check.role not in ["admin", "teacher"]:
    return RedirectResponse(url="/dashboard", status_code=303)

  db.add(
      Question(
          book_id=book_id,
          unit_name=unit_name,
          outcome_code=outcome_code,
          answer_key=answer_key,
      )
  )
  db.commit()
  return RedirectResponse(url="/dashboard", status_code=303)


@app.post("/log_wrong_question")
def log_wrong_question(
    student_id: int = Form(...),
    question_id: int = Form(...),
    source: str = Form(...),
    db: Session = Depends(get_db),
    cookie_user: str = Cookie(None),
):
  if not cookie_user:
    return RedirectResponse(url="/", status_code=303)

  db.add(
      WrongQuestionPool(
          student_id=student_id,
          question_id=question_id,
          source=source,
          is_active=True,
      )
  )
  db.commit()
  return RedirectResponse(url=f"/student/{student_id}", status_code=303)


@app.post(
    "/generate_custom_test/{student_id}", response_class=HTMLResponse
)
def generate_custom_test(
    request: Request,
    student_id: int,
    username: str = Cookie(None),
    db: Session = Depends(get_db),
):
  if not username:
    return RedirectResponse(url="/", status_code=303)

  logged_in_user = db.query(User).filter_by(username=username).first()
  current_role = logged_in_user.role if logged_in_user else "parent"

  student_wrongs = (
      db.query(WrongQuestionPool)
      .filter_by(student_id=student_id, is_active=True)
      .all()
  )
  selected_student = db.query(Student).filter_by(id=student_id).first()
  test_questions = [
      db.query(Question).filter_by(id=w.question_id).first()
      for w in student_wrongs
  ]

  return templates.TemplateResponse(
      request,
      "index.html",
      {
          "students": db.query(Student).all(),
          "books": db.query(Book).all(),
          "questions": db.query(Question).all(),
          "users": db.query(User).all(),
          "wrong_pools": db.query(WrongQuestionPool)
          .filter_by(is_active=True)
          .all(),
          "commands": db.query(ScheduleCommand).all(),
          "selected_student": selected_student,
          "student_wrongs": student_wrongs,
          "student_commands": db.query(ScheduleCommand)
          .filter_by(student_id=student_id)
          .all(),
          "test_result": [q for q in test_questions if q],
          "current_user": username,
          "current_role": current_role,
      },
  )


@app.post("/clear_wrong_pool/{student_id}")
def clear_wrong_pool(
    student_id: int,
    db: Session = Depends(get_db),
    cookie_user: str = Cookie(None),
):
  user_check = db.query(User).filter_by(username=cookie_user).first()
  if not user_check or user_check.role not in ["admin", "teacher"]:
    return RedirectResponse(url=f"/student/{student_id}", status_code=303)

  for wq in (
      db.query(WrongQuestionPool)
      .filter_by(student_id=student_id, is_active=True)
      .all()
  ):
    wq.is_active = False
  db.commit()
  return RedirectResponse(url=f"/student/{student_id}", status_code=303)


@app.post("/add_schedule_command")
def add_schedule_command(
    student_id: int = Form(...),
    subject: str = Form(...),
    unit_name: str = Form(...),
    book_source: str = Form(...),
    question_count_per_day: int = Form(...),
    target_date: date = Form(...),
    db: Session = Depends(get_db),
    cookie_user: str = Cookie(None),
):
  user_check = db.query(User).filter_by(username=cookie_user).first()
  if not user_check or user_check.role not in ["admin", "teacher"]:
    return RedirectResponse(url="/dashboard", status_code=303)

  db.add(
      ScheduleCommand(
          student_id=student_id,
          subject=subject,
          unit_name=unit_name,
          book_source=book_source,
          question_count_per_day=question_count_per_day,
          target_date=target_date,
      )
  )
  db.commit()
  return RedirectResponse(url=f"/student/{student_id}", status_code=303)


# --- ADIM 4: GÜVENLİK BAŞLIKLARI (SECURITY HEADERS) ---
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
  response = await call_next(request)
  response.headers["X-Frame-Options"] = "DENY"
  response.headers["X-Content-Type-Options"] = "nosniff"
  response.headers["X-XSS-Protection"] = "1; mode=block"
  return response