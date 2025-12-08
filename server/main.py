from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Form
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

import uuid
import os
import sqlite3
from datetime import datetime

from image_handler import (
    detect_edges_custom_scharr, 
    detect_edges_opencv_scharr,  
    calculate_metrics
)

app = FastAPI(title="Edge Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # ⚠️ Только для разработки!
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("results", exist_ok=True)

app.mount("/static/uploads", StaticFiles(directory="uploads"), name="static_uploads")
app.mount("/static/results", StaticFiles(directory="results"), name="static_results")

def init_db():
    conn = sqlite3.connect('edge_detection.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            task_id TEXT PRIMARY KEY,
            original_image_path TEXT,
            threshold INTEGER DEFAULT 70,
            status TEXT,
            created_at TEXT
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS processing_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT,
            algorithm_type TEXT,
            processed_image_path TEXT,
            processing_time_ms INTEGER,
            edges_detected_count INTEGER
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS accuracy_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT,
            precision REAL,
            recall REAL,
            f1_score REAL,
            accuracy REAL
        )
    ''')
    
    conn.commit()
    conn.close()

init_db()

def get_db_connection():
    return sqlite3.connect('edge_detection.db')

def process_image_task(task_id: str):
    conn = get_db_connection()
    
    try:
        conn.execute("UPDATE tasks SET status = 'processing' WHERE task_id = ?", (task_id,))
        conn.commit()
        
        cursor = conn.execute("SELECT original_image_path, threshold FROM tasks WHERE task_id = ?", (task_id,))
        row = cursor.fetchone()
        if not row:
            raise ValueError("Task not found")
        original_filename, threshold = row
        
        original_path = f"uploads/{original_filename}"
        
        if not os.path.exists(original_path):
            raise FileNotFoundError(f"Файл не найден: {original_path}")
        
        # Кастомный алгоритм с порогом
        custom_result, custom_time, custom_edges = detect_edges_custom_scharr(original_path, threshold=threshold)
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
        conn.execute('''
            INSERT INTO processing_results (task_id, algorithm_type, processed_image_path, processing_time_ms, edges_detected_count)
            VALUES (?, ?, ?, ?, ?)
        ''', (task_id, "custom", custom_filename, custom_time, custom_edges))
        
        conn.execute('''
            INSERT INTO processing_results (task_id, algorithm_type, processed_image_path, processing_time_ms, edges_detected_count)
            VALUES (?, ?, ?, ?, ?)
        ''', (task_id, "opencv", opencv_filename, opencv_time, opencv_edges))
        
        conn.execute('''
            INSERT INTO accuracy_metrics (task_id, precision, recall, f1_score, accuracy)
            VALUES (?, ?, ?, ?, ?)
        ''', (task_id, metrics["precision"], metrics["recall"], metrics["f1_score"], metrics["accuracy"]))
        
        conn.execute("UPDATE tasks SET status = 'completed' WHERE task_id = ?", (task_id,))
        conn.commit()
        
        print(f"Задача {task_id} успешно обработана с порогом {threshold}")
        print(f"Метрики: Precision={metrics['precision']:.3f}, Recall={metrics['recall']:.3f}, F1={metrics['f1_score']:.3f}")
        
    except Exception as e:
        print(f"Ошибка в задаче {task_id}: {str(e)}")
        conn.execute("UPDATE tasks SET status = 'error' WHERE task_id = ?", (task_id,))
        conn.commit()
    finally:
        conn.close()

@app.post("/upload")
async def upload_image(file: UploadFile = File(...), threshold: int = Form(70)):
    if not file.content_type.startswith('image/'):
        raise HTTPException(400, "Файл должен быть изображением")
    
    # Ограничение диапазона
    threshold = max(10, min(255, threshold))

    task_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename)[1] or '.jpg'
    filename = f"{task_id}{file_extension}"
    file_path = f"uploads/{filename}"
    
    with open(file_path, "wb") as buffer:
        content = await file.read()
        buffer.write(content)
    
    conn = get_db_connection()
    conn.execute('''
        INSERT INTO tasks (task_id, original_image_path, threshold, status, created_at)
        VALUES (?, ?, ?, ?, ?)
    ''', (task_id, filename, threshold, "uploaded", datetime.now().isoformat()))
    conn.commit()
    conn.close()
    
    print(f"Загружено изображение: {file.filename} -> {task_id}, порог: {threshold}")
    return {"task_id": task_id, "status": "uploaded"}

@app.post("/process/{task_id}")
async def process_image(task_id: str, background_tasks: BackgroundTasks):
    conn = get_db_connection()
    cursor = conn.execute("SELECT status FROM tasks WHERE task_id = ?", (task_id,))
    task = cursor.fetchone()
    conn.close()
    
    if not task:
        raise HTTPException(404, "Задача не найдена")
    
    if task[0] != "uploaded":
        raise HTTPException(400, "Задача уже обрабатывается или завершена")
    
    background_tasks.add_task(process_image_task, task_id)
    return {"status": "processing_started", "task_id": task_id}

@app.get("/results/{task_id}")
async def get_results(task_id: str):
    conn = get_db_connection()
    
    cursor = conn.execute("SELECT status, original_image_path FROM tasks WHERE task_id = ?", (task_id,))
    task = cursor.fetchone()
    
    if not task:
        conn.close()
        raise HTTPException(404, "Задача не найдена")
    
    status, original_filename = task
    
    if status != "completed":
        conn.close()
        return {"status": status}
    
    cursor = conn.execute('''
        SELECT algorithm_type, processed_image_path, processing_time_ms, edges_detected_count 
        FROM processing_results WHERE task_id = ?
    ''', (task_id,))
    results = cursor.fetchall()
    
    cursor = conn.execute('''
        SELECT precision, recall, f1_score, accuracy 
        FROM accuracy_metrics WHERE task_id = ?
    ''', (task_id,))
    metrics_data = cursor.fetchone()
    conn.close()
    
    response = {
        "status": status,
        "original_image": f"/static/uploads/{original_filename}",
        "results": [],
        "metrics": {}
    }
    
    for algo_type, processed_filename, time_ms, edges_count in results:
        response["results"].append({
            "algorithm_type": algo_type,
            "processed_image_path": f"/static/results/{processed_filename}",
            "processing_time_ms": time_ms,
            "edges_detected_count": edges_count
        })
    
    if metrics_data:
        precision, recall, f1_score, accuracy = metrics_data
        response["metrics"] = {
            "precision": precision,
            "recall": recall,
            "f1_score": f1_score,
            "accuracy": accuracy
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
async def list_tasks():
    conn = get_db_connection()
    cursor = conn.execute("SELECT task_id, status, created_at FROM tasks ORDER BY created_at DESC")
    tasks = cursor.fetchall()
    conn.close()
    
    return {"tasks": [
        {
            "task_id": task[0],
            "status": task[1],
            "created_at": task[2]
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