import requests
import os

# отладочный файл
def test_upload():
    print("Тестируем загрузку файла...")
    
    # Создать тестовое изображение
    from PIL import Image
    import numpy as np
    
    # Создать простое изображение 100x100
    img_array = np.random.randint(0, 255, (100, 100, 3), dtype=np.uint8)
    img = Image.fromarray(img_array)
    test_image_path = "test_image.jpg"
    img.save(test_image_path)
    print(f"Создано тестовое изображение: {test_image_path}")
    
    try:
        # Попытка загрузить
        with open(test_image_path, "rb") as f:
            files = {"file": ("test.jpg", f, "image/jpeg")}
            response = requests.post("http://localhost:8000/upload", files=files, timeout=10)
        
        print(f"📤 Статус ответа: {response.status_code}")
        if response.status_code == 200:
            print(f"✅ Успех: {response.json()}")
        else:
            print(f"Ошибка: {response.text}")
            
    except Exception as e:
        print(f"Критическая ошибка: {e}")
    
    # Удалить тестовый файл
    if os.path.exists(test_image_path):
        os.remove(test_image_path)

if __name__ == "__main__":
    test_upload()