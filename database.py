from sqlalchemy import create_engine, Column, Integer, String, ForeignKey, Date, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship

SQLALCHEMY_DATABASE_URL = "sqlite:///./ogrenci_takip.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password = Column(String)
    role = Column(String) # 'admin', 'teacher', 'parent'

class Student(Base):
    __tablename__ = "students"
    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String, index=True)

    wrong_questions = relationship("WrongQuestionPool", back_populates="student", cascade="all, delete-orphan")
    schedule_commands = relationship("ScheduleCommand", back_populates="student", cascade="all, delete-orphan")

class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    subject = Column(String)

    questions = relationship("Question", back_populates="book", cascade="all, delete-orphan")

class Question(Base):
    __tablename__ = "questions"
    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id"))
    unit_name = Column(String)
    outcome_code = Column(String)
    answer_key = Column(String)

    book = relationship("Book", back_populates="questions")

class WrongQuestionPool(Base):
    __tablename__ = "wrong_question_pool"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    question_id = Column(Integer, ForeignKey("questions.id"))
    source = Column(String)
    is_active = Column(Boolean, default=True)

    student = relationship("Student", back_populates="wrong_questions")

class ScheduleCommand(Base):
    __tablename__ = "schedule_commands"
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    subject = Column(String)
    unit_name = Column(String)
    book_source = Column(String)
    question_count_per_day = Column(Integer)
    target_date = Column(Date)

    student = relationship("Student", back_populates="schedule_commands")

Base.metadata.create_all(bind=engine)