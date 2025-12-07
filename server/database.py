from sqlalchemy import create_engine, Column, String, Integer, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
import datetime
import os

# Настройка SQLite базы данных
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "edge_detection.db")
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

print(f"База данных: {DATABASE_PATH}")

# Создать движок БД
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=True 
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Task(Base):
    __tablename__ = "tasks"
    
    task_id = Column(String, primary_key=True)
    original_image_path = Column(Text)
    threshold = Column(Integer, default=70) 
    status = Column(String(20), default="uploaded")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

class ProcessingResult(Base):
    __tablename__ = "processing_results"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String)
    algorithm_type = Column(String(10))
    processed_image_path = Column(Text)
    processing_time_ms = Column(Integer)
    edges_detected_count = Column(Integer)

class AccuracyMetrics(Base):
    __tablename__ = "accuracy_metrics"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    task_id = Column(String)
    precision = Column(Integer)
    recall = Column(Integer)
    f1_score = Column(Integer)
    accuracy = Column(Integer)

def create_tables():
    """Создать таблицы в базе данных"""
    print("Создание таблиц...")
    Base.metadata.create_all(bind=engine)
    print("Таблицы созданы: tasks, processing_results, accuracy_metrics")

def get_db():
    """Генератор сессий БД для FastAPI"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()