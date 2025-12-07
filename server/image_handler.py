import time
import math
from PIL import Image
import cv2
import numpy as np
from typing import Tuple, Dict
import os

###----- Р У Ч Н О Й   А Л Г О Р И Т М -----###
def detect_edges_custom_scharr(image_path: str, threshold: int = 70) -> Tuple[Image.Image, int, int]:
    start_time = time.time()
    
    print(f"Применяем кастомный оператор Шарра (ручная свертка) с порогом {threshold}...")
    
    try:
        # Загрузить изображение через PIL
        img = Image.open(image_path)
        gray = img.convert('L')
        pixels = gray.load()
        width, height = gray.size
        
        # Создать результат
        result_img = Image.new('L', (width, height))
        result_pixels = result_img.load()
        
        # Ядра Шарра
        kernel_x = [[-3, 0, 3], 
                    [-10, 0, 10], 
                    [-3, 0, 3]]
        
        kernel_y = [[-3, -10, -3], 
                    [0, 0, 0], 
                    [3, 10, 3]]
        
        edges_count = 0
        
        # Ручная свертка с оператором Шарра
        for x in range(1, width - 1):
            for y in range(1, height - 1):
                # Градиент по X
                gx = 0
                for i in range(3):
                    for j in range(3):
                        pixel_x = x + i - 1
                        pixel_y = y + j - 1
                        gx += pixels[pixel_x, pixel_y] * kernel_x[i][j]
                
                # Градиент по Y
                gy = 0
                for i in range(3):
                    for j in range(3):
                        pixel_x = x + i - 1
                        pixel_y = y + j - 1
                        gy += pixels[pixel_x, pixel_y] * kernel_y[i][j]
                
                # Амплитуда градиента
                magnitude = math.sqrt(gx*gx + gy*gy)
                
                if magnitude > threshold:
                    result_pixels[x, y] = 255
                    edges_count += 1
                else:
                    result_pixels[x, y] = 0
        
        # Заполнить границы черным
        for x in range(width):
            result_pixels[x, 0] = 0
            result_pixels[x, height-1] = 0
        for y in range(height):
            result_pixels[0, y] = 0
            result_pixels[width-1, y] = 0
        
        processing_time = int((time.time() - start_time) * 1000) # в миллисекундах
        
        print(f"Кастомный Шарр: {processing_time}мс, границ: {edges_count}, порог: {threshold}")
        
        return result_img, processing_time, edges_count
        
    except Exception as e:
        print(f"Ошибка в кастомном алгоритме: {e}")
        img = Image.open(image_path)
        gray = img.convert('L')
        result_img = Image.new('L', gray.size, color=0)
        processing_time = int((time.time() - start_time) * 1000)
        return result_img, processing_time, 0

###----- Э Т А Л О Н Н Ы Й   А Л Г О Р И Т М -----###
def detect_edges_opencv_scharr(image_path: str) -> Tuple[Image.Image, int, int]:
    start_time = time.time()
    
    print("Применяем оператор Шарра из OpenCV...")
    
    try:
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Файл не найден: {image_path}")
        
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise ValueError(f"Не удалось загрузить изображение: {image_path}")
        
        grad_x = cv2.Scharr(img, cv2.CV_64F, 1, 0)
        grad_y = cv2.Scharr(img, cv2.CV_64F, 0, 1)
        
        abs_grad_x = cv2.convertScaleAbs(grad_x)
        abs_grad_y = cv2.convertScaleAbs(grad_y)
        
        scharr_result = cv2.addWeighted(abs_grad_x, 0.5, abs_grad_y, 0.5, 0)
        
        # Порог в OpenCV оставим фиксированным (можно параметризовать отдельно)
        _, binary_result = cv2.threshold(scharr_result, 50, 255, cv2.THRESH_BINARY)
        
        edges_count = cv2.countNonZero(binary_result)
        
        result_pil = Image.fromarray(binary_result)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        print(f"OpenCV Шарр: {processing_time}ms, границ: {edges_count}")
        
        return result_pil, processing_time, edges_count
        
    except Exception as e:
        print(f"Ошибка в OpenCV алгоритме: {e}")
        img = Image.open(image_path)
        gray = img.convert('L')
        result_img = Image.new('L', gray.size, color=0)
        processing_time = int((time.time() - start_time) * 1000)
        return result_img, processing_time, 0

###----- В Ы Ч И С Л Е Н И Е   М Е Т Р И К-----###
def calculate_metrics(custom_result: Image.Image, opencv_result: Image.Image) -> Dict:
    try:
        if custom_result.size != opencv_result.size:
            opencv_result = opencv_result.resize(custom_result.size)
        
        custom_array = np.array(custom_result)
        opencv_array = np.array(opencv_result)
        
        custom_binary = (custom_array > 0)
        opencv_binary = (opencv_array > 0)
        
        tp = np.sum(np.logical_and(custom_binary, opencv_binary))
        fp = np.sum(np.logical_and(custom_binary, np.logical_not(opencv_binary)))
        fn = np.sum(np.logical_and(np.logical_not(custom_binary), opencv_binary))
        tn = np.sum(np.logical_and(np.logical_not(custom_binary), np.logical_not(opencv_binary)))

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        accuracy = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0
        
        return {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1_score, 4),
            "accuracy": round(accuracy, 4),
            "true_positives": int(tp),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_negatives": int(tn)
        }
    except Exception as e:
        print(f"Ошибка при расчете метрик: {e}")
        return {
            "precision": 0.0,
            "recall": 0.0,
            "f1_score": 0.0,
            "accuracy": 0.0,
            "true_positives": 0,
            "false_positives": 0,
            "false_negatives": 0,
            "true_negatives": 0
        }