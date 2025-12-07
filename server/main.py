from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import uuid
import os
import datetime
from typing import List

from image_handler import (
    detect_edges_custom_scharr, 
    detect_edges_opencv_scharr,  
    calculate_metrics
)
from database import SessionLocal, Task, ProcessingResult, AccuracyMetrics, create_tables

app = FastAPI(title="Edge Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("results", exist_ok=True)

app.mount("/static/uploads", StaticFiles(directory="uploads"), name="static_uploads")
app.mount("/static/results", StaticFiles(directory="results"), name="static_results")

# Инициализация БД при запуске
@app.on_event("startup")
def startup_event():
    create_tables()

# Получить сессии БД
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def process_image_task(task_id: str):
    db = SessionLocal()
    
    try:
        # Обновить статус задачи
        task = db.query(Task).filter(Task.task_id == task_id).first()
        if not task:
            raise ValueError("Task not found")
        
        task.status = "processing"
        db.commit()
        
        original_path = f"uploads/{task.original_image_path}"
        
        if not os.path.exists(original_path):
            raise FileNotFoundError(f"Файл не найден: {original_path}")
        
        # Кастомный алгоритм с порогом
        custom_result, custom_time, custom_edges = detect_edges_custom_scharr(
            original_path, 
            threshold=task.threshold
        )
        custom_filename = f"{task_id}_custom.jpg"
        custom_path = f"results/{custom_filename}"
        custom_result.save(custom_path, "JPEG", quality=95)
        
        # OpenCV алгоритм
        opencv_result, opencv_time, opencv_edges = detect_edges_opencv_scharr(original_path)
        opencv_filename = f"{task_id}_opencv.jpg"
        opencv_path = f"results/{opencv_filename}"
        opencv_result.save(opencv_path, "JPEG", quality=95)
        
        # Метрики
        metrics = calculate_metrics(custom_result, opencv_result)
        
        # Сохранение результатов
        custom_result_record = ProcessingResult(
            task_id=task_id,
            algorithm_type="custom",
            processed_image_path=custom_filename,
            processing_time_ms=custom_time,
            edges_detected_count=custom_edges
        )
        
        opencv_result_record = ProcessingResult(
            task_id=task_id,
            algorithm_type="opencv",
            processed_image_path=opencv_filename,
            processing_time_ms=opencv_time,
            edges_detected_count=opencv_edges
        )
        
        metrics_record = AccuracyMetrics(
            task_id=task_id,
            precision=metrics["precision"],
            recall=metrics["recall"],
            f1_score=metrics["f1_score"],
            accuracy=metrics["accuracy"]
        )
        
        db.add(custom_result_record)
        db.add(opencv_result_record)
        db.add(metrics_record)
        
        # Обновить статус задачи
        task.status = "completed"
        db.commit()
        
        print(f"Задача {task_id} успешно обработана с порогом {task.threshold}")
        print(f"Метрики: Precision={metrics['precision']:.3f}, Recall={metrics['recall']:.3f}, F1={metrics['f1_score']:.3f}")
        
    except Exception as e:
        print(f"Ошибка в задаче {task_id}: {str(e)}")
        if task:
            task.status = "error"
            db.commit()
    finally:
        db.close()

@app.post("/upload")
async def upload_image(
    file: UploadFile = File(...), 
    threshold: int = 70,
    db: Session = Depends(get_db)
):
    if not file.content_type.startswith('image/'):
        raise HTTPException(400, "Файл должен быть изображением")
    
    # Ограничение диапазона
    threshold = max(1, min(255, threshold))

    task_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1] or '.jpg'
    filename = f"{task_id}{file_extension}"
    file_path = f"uploads/{filename}"
    
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    # Создание записи задачи
    task = Task(
        task_id=task_id,
        original_image_path=filename,
        threshold=threshold,
        status="uploaded",
        created_at=datetime.datetime.utcnow()
    )
    
    db.add(task)
    db.commit()
    
    print(f"Загружено изображение: {file.filename} -> {task_id}, порог: {threshold}")
    return {"task_id": task_id, "status": "uploaded"}

@app.post("/process/{task_id}")
async def process_image(task_id: str, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.task_id == task_id).first()
    
    if not task:
        raise HTTPException(404, "Задача не найдена")
    
    if task.status != "uploaded":
        raise HTTPException(400, "Задача уже обрабатывается или завершена")
    
    background_tasks.add_task(process_image_task, task_id)
    return {"status": "processing_started", "task_id": task_id}

@app.get("/results/{task_id}")
async def get_results(task_id: str, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.task_id == task_id).first()
    
    if not task:
        raise HTTPException(404, "Задача не найдена")
    
    if task.status != "completed":
        return {"status": task.status}
    
    # Получаем результаты обработки
    processing_results = db.query(ProcessingResult).filter(
        ProcessingResult.task_id == task_id
    ).all()
    
    # Получаем метрики
    metrics = db.query(AccuracyMetrics).filter(
        AccuracyMetrics.task_id == task_id
    ).first()
    
    response = {
        "status": task.status,
        "original_image": f"/static/uploads/{task.original_image_path}",
        "threshold": task.threshold,
        "created_at": task.created_at.isoformat() if task.created_at else None,
        "results": [],
        "metrics": {}
    }
    
    for result in processing_results:
        response["results"].append({
            "algorithm_type": result.algorithm_type,
            "processed_image_path": f"/static/results/{result.processed_image_path}",
            "processing_time_ms": result.processing_time_ms,
            "edges_detected_count": result.edges_detected_count
        })
    
    if metrics:
        response["metrics"] = {
            "precision": metrics.precision,
            "recall": metrics.recall,
            "f1_score": metrics.f1_score,
            "accuracy": metrics.accuracy
        }
    
    print(f"Возвращаем результаты для {task_id}")
    return response

@app.get("/files/uploads/{filename}")
async def get_uploaded_file(filename: str):
    file_path = f"uploads/{filename}"
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(404, "Файл не найден")

@app.get("/files/results/{filename}")
async def get_result_file(filename: str):
    file_path = f"results/{filename}"
    if os.path.exists(file_path):
        return FileResponse(file_path)
    raise HTTPException(404, "Файл не найден")

@app.get("/tasks")
async def list_tasks(db: Session = Depends(get_db)):
    tasks = db.query(Task).order_by(Task.created_at.desc()).all()
    
    return {"tasks": [
        {
            "task_id": task.task_id,
            "original_image": f"/static/uploads/{task.original_image_path}",
            "threshold": task.threshold,
            "status": task.status,
            "created_at": task.created_at.isoformat() if task.created_at else None
        }
        for task in tasks
    ]}

@app.get("/")
async def root():
    return {
        "message": "Edge Detection API работает!",
        "algorithms": [
            "Кастомный оператор Шарра (ручная свертка)",
            "OpenCV оператор Шарра (библиотечная реализация)"
        ],
        "endpoints": {
            "upload": "POST /upload (с параметром threshold)",
            "process": "POST /process/{task_id}", 
            "results": "GET /results/{task_id}",
            "files": "GET /files/{uploads|results}/{filename}",
            "tasks": "GET /tasks"
        }
    }

if __name__ == "__main__":
    import uvicorn
    print("Запуск сервера обнаружения границ с поддержкой порога...")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")