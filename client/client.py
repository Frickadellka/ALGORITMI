import requests
import time
import os
import webbrowser

class FixedEdgeClient:
    def __init__(self, server_url="http://localhost:8000"):
        self.server_url = server_url
        
    def create_test_image(self):
        # Создать тестовое изображение с чёткими границами
        from PIL import Image, ImageDraw
        
        # Создать изображение с разными фигурами
        img = Image.new('RGB', (768, 768), color='white')
        draw = ImageDraw.Draw(img)

        # Прямоугольник 1 (вертикальный)
        draw.rectangle([50, 50, 200, 200], fill='black', outline='red', width=3)

        # Прямоугольник 2 (горизонтальный)
        draw.rectangle([400, 300, 600, 400], fill='green', outline='darkgreen', width=3)

        # Эллипс 1 (круг)
        draw.ellipse([200, 50, 300, 150], fill='pink', outline='purple', width=2)

        # Эллипс 2 (вертикальный овал)
        draw.ellipse([500, 50, 700, 250], fill='lightblue', outline='darkblue', width=2)

        # Эллипс 3 (горизонтальный овал)
        draw.ellipse([100, 400, 300, 500], fill='orange', outline='red', width=2)

        # Треугольник
        draw.polygon([(350, 150), (300, 250), (400, 250)], fill='yellow', outline='purple', width=2)

        # Сетка из линий
        # Вертикальные линии
        for i in range(15):
            x = 50 + i * 50
            draw.line([x, 550, x, 750], fill='gray', width=1)

        # Горизонтальные линии  
        for i in range(15):
            y = 550 + i * 15
            draw.line([50, y, 700, y], fill='black', width=1)

        # Диагональные линии
        for i in range(10):
            draw.line([50 + i*20, 200, 150 + i*20, 300], fill='lightgray', width=1) 
            draw.line([600 - i*20, 200, 500 - i*20, 300], fill='lightgray', width=1)
                
        img.save('test_image_edges.jpg', "JPEG", quality=100)
        print("Создано тестовое изображение с границами: test_image_edges.jpg")
        return 'test_image_edges.jpg'
    
    ###----- З А Г Р У З К А   И   О Б Р А Б О Т К А -----###
    def upload_and_process(self, image_path=None):
        """Полный цикл обработки с двумя алгоритмами"""
        if image_path is None:
            image_path = self.create_test_image()
        
        if not os.path.exists(image_path):
            print(f"Файл не найден: {image_path}")
            return
        
        print(f"Обрабатываем: {os.path.basename(image_path)}")
        print(f"Сервер: {self.server_url}")
        
        try:
            # 1. Загрузка изображения
            print("Загружаем изображение...")
            with open(image_path, "rb") as f:
                files = {"file": (os.path.basename(image_path), f, "image/jpeg")}
                response = requests.post(f"{self.server_url}/upload", files=files)
            
            if response.status_code != 200:
                print(f"Ошибка загрузки: {response.text}")
                return
            
            task_data = response.json()
            task_id = task_data["task_id"]
            print(f"Изображение загружено. ID задачи: {task_id}")
            
            # 2. Запуск обработки
            print("Запускаем обработку...")
            response = requests.post(f"{self.server_url}/process/{task_id}")
            
            if response.status_code != 200:
                print(f"Ошибка запуска обработки: {response.text}")
                return
            
            # 3. Ожидание результатов
            print("Обрабатываем изображение двумя алгоритмами...")
            print("Кастомный оператор Шарра")
            print("Эталонный алгоритм из OpenCV")
            
            for i in range(15):  # максимум 15 попыток
                time.sleep(2)
                
                response = requests.get(f"{self.server_url}/results/{task_id}")
                if response.status_code != 200:
                    print(f"Ошибка проверки статуса: {response.status_code}")
                    continue
                
                data = response.json()
                
                if data["status"] == "completed":
                    print("Обработка завершена!")
                    self.show_detailed_results(data)
                    break
                    
                elif data["status"] == "error":
                    print("Ошибка обработки на сервере")
                    break
                elif data["status"] == "processing":
                    if i % 3 == 0:
                        print(f"Обработка... ({i+1}/15)")
                else:
                    print(f"Статус: {data['status']}")
            else:
                print("Время обработки истекло")
                
        except requests.exceptions.ConnectionError:
            print("Не удается подключиться к серверу!")
            print("Убедитесь, что сервер запущен")
        except Exception as e:
            print(f"Неожиданная ошибка: {e}")
    
    ###----- В Ы В О Д   Р Е З У Л Ь Т А Т О В-----###
    def show_detailed_results(self, results):
        print("\n" + "=" * 70)
        print("ДЕТАЛЬНЫЕ РЕЗУЛЬТАТЫ ОБНАРУЖЕНИЯ ГРАНИЦ")
        print("=" * 70)
        
        print(f"Исходное изображение: {self.server_url}{results['original_image']}")
        
        print("\nСРАВНЕНИЕ АЛГОРИТМОВ:")
        print("-" * 50)
        
        for result in results["results"]:
            algo_name = "КАСТОМНЫЙ ШАРР" if result["algorithm_type"] == "custom" else "ЭТАЛОННЫЙ ШАРР ИЗ OPENCV"
            time_ms = result["processing_time_ms"]
            edges_count = result["edges_detected_count"]
            
            print(f"{algo_name}:")
            print(f"Время: {time_ms} ms")
            print(f"Обнаружено границ: {edges_count} пикселей")
            print(f"Файл: {self.server_url}{result['processed_image_path']}")
            print()
        
        # Метрики точности
        if results.get("metrics"):
            metrics = results["metrics"]
            print("МЕТРИКИ ТОЧНОСТИ (кастомный / эталонный):")
            print("-" * 50)
            print(f"Precision: {metrics['precision']:.3f}")
            print(f"Recall:    {metrics['recall']:.3f}")
            print(f"F1-score:  {metrics['f1_score']:.3f}")
            print(f"Accuracy:  {metrics['accuracy']:.3f}")
            print()
        
        print("-----   ССЫЛКИ ДЛЯ ПРОСМОТРА:   -----")
        print("-" * 30)
        print(f"   Исходное: {self.server_url}{results['original_image']}")
        for result in results["results"]:
            algo = "custom" if result["algorithm_type"] == "custom" else "reference"
            print(f"   {algo}: {self.server_url}{result['processed_image_path']}")
        
        # Автоматическое открытие в браузере
        print("\nОткрываю результаты в браузере...")
        
        # Открываем все изображения
        webbrowser.open(f"{self.server_url}{results['original_image']}")
        for result in results["results"]:
            webbrowser.open(f"{self.server_url}{result['processed_image_path']}")
        
        print("=" * 70)

    ###----- В Ы В О Д   С Т А Т И С Т И К И-----###
    def show_database_stats(self):
        """Вывод статистики базы данных с метриками точности"""
        try:
            print("\n" + "=" * 70)
            print("СТАТИСТИКА БАЗЫ ДАННЫХ")
            print("=" * 70)
            
            # Получаем список всех задач
            response = requests.get(f"{self.server_url}/tasks")
            if response.status_code != 200:
                print("Ошибка: Не удалось получить данные из БД")
                return
            
            tasks = response.json()["tasks"]
            
            # Сортируем задачи по времени создания (новые сверху)
            tasks.sort(key=lambda x: x['created_at'], reverse=True)
            
            # Статистика по статусам
            status_count = {}
            completed_tasks = []
            for task in tasks:
                status = task['status']
                status_count[status] = status_count.get(status, 0) + 1
                if status == 'completed':
                    completed_tasks.append(task)
            
            print(f"\nОБЩАЯ СТАТИСТИКА:")
            print("-" * 40)
            print(f"   Всего задач: {len(tasks)}")
            for status, count in status_count.items():
                print(f"   {status}: {count}")
            
            # Таблица метрик точности для завершенных задач
            if completed_tasks:
                print(f"\nТАБЛИЦА МЕТРИК ТОЧНОСТИ:")
                print("-" * 110)
                print(f"| {'Время создания':<19} | {'ID задачи':<36} | {'Precision':<9} | {'Recall':<9} | {'F1-score':<9} | {'Accuracy':<9} |")
                print("-" * 110)
                
                for task in completed_tasks[:10]:  # Последние 10 завершенных задач
                    result_response = requests.get(f"{self.server_url}/results/{task['task_id']}")
                    if result_response.status_code == 200:
                        result_data = result_response.json()
                        metrics = result_data.get('metrics', {})
                        
                        if metrics:
                            precision = metrics.get('precision', 0)
                            recall = metrics.get('recall', 0)
                            f1_score = metrics.get('f1_score', 0)
                            accuracy = metrics.get('accuracy', 0)
                            
                            # Форматирование времени создания
                            created_time = task['created_at']
                            if 'T' in created_time:
                                date_part, time_part = created_time.split('T')
                                time_part = time_part.split('.')[0]
                                formatted_time = f"{date_part} {time_part}"
                            else:
                                formatted_time = created_time[:19]
                            
                            precision_str = f"{precision:.4f}"
                            recall_str = f"{recall:.4f}"
                            f1_str = f"{f1_score:.4f}"
                            accuracy_str = f"{accuracy:.4f}"
                            
                            print(f"| {formatted_time} | {task['task_id']} | {precision_str:<9} | {recall_str:<9} | {f1_str:<9} | {accuracy_str:<9} |")
                
                print("-" * 110)
            
            
            # Детальная информация о задачах
            print(f"\nПОСЛЕДНИЕ ЗАДАЧИ:")
            print("-" * 80)
            print(f"| {'Время создания':<19} | {'Статус':<12} | {'ID задачи':<39} |")
            print("-" * 80)
            
            for task in tasks[:10]:  # Последние 10 задач
                # Форматирование времени создания
                created_time = task['created_at']
                if 'T' in created_time:
                    date_part, time_part = created_time.split('T')
                    time_part = time_part.split('.')[0] 
                    formatted_time = f"{date_part} {time_part}"
                else:
                    formatted_time = created_time[:19]
                
                status = task['status']
                task_id_short = task['task_id']
                
                print(f"| {formatted_time} | {status:<12} | {task_id_short:<39} |")
                print("-" * 80)
                
                # Если задача завершена, показать детальную информацию
                if task['status'] == 'completed':
                    result_response = requests.get(f"{self.server_url}/results/{task['task_id']}")
                    if result_response.status_code == 200:
                        result_data = result_response.json()
                        if result_data.get('results'):
                            print(f"|{'':<21}| {'Алгоритм':<12} | {'Время':<18} | {'Границ':<18} |")
                            print(f"|{'':<21}|{'-'*14}|{'-'*20}|{'-'*20}|")
                            for result in result_data['results']:
                                algo = "Кастомный" if result['algorithm_type'] == 'custom' else 'OpenCV'
                                time_ms = result['processing_time_ms']
                                edges = result['edges_detected_count']
                                print(f"|{'':<21}| {algo:<12} | {time_ms:<18} | {edges:<18} |")
                
                print("-" * 80)
            
            if len(tasks) > 10:
                print(f"   ... и еще {len(tasks) - 10} задач")
                
        except requests.exceptions.ConnectionError:
            print("Ошибка: Не могу подключиться к серверу!")
        except Exception as e:
            print(f"Ошибка при получении статистики: {e}")




def main():
    print("КЛИЕНТ ОБНАРУЖЕНИЯ ГРАНИЦ")
    print("=" * 55)
    print("Алгоритмы: Кастомный Шарр + Эталонный Шарр")
    print("=" * 55)
    
    client = FixedEdgeClient()
    
    while True:
        print("\nВыберите действие:")
        print("1 - Использовать тестовое изображение")
        print("2 - Указать путь к своему изображению")
        print("3 - Показать все задачи")
        print("4 - Вывести статистику")
        print("5 - Выход")
        
        choice = input("Ваш выбор (1/2/3/4/5): ").strip()
        
        if choice == "1":
            client.upload_and_process()
        elif choice == "2":
            path = input("Введите путь к изображению: ").strip()
            if path and os.path.exists(path):
                client.upload_and_process(path)
            else:
                print("Файл не найден или путь пустой")
        elif choice == "3":
            try:
                response = requests.get("http://localhost:8000/tasks")
                if response.status_code == 200:
                    tasks = response.json()["tasks"]
                    print(f"\nВсего задач: {len(tasks)}")
                    for task in tasks:
                        print(f"   {task['task_id']} - {task['status']} - {task['created_at']}")
                else:
                    print("Не удалось получить список задач")
            except:
                print("Сервер не доступен")
        elif choice == "4":
            client.show_database_stats()
        elif choice == "5":
            print("Выход из программы...")
            break
        else:
            print("Неизвестная команда")

if __name__ == "__main__":
    main()