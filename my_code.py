import re

class ProductSearcher:
    def __init__(self):
        self.products = []

    def normalize(self, text):
        """Функция нормализации"""
        if not text:
            return ""

        text = text.lower()
        # Замена ё на е
        text = text.replace('ё', 'е')

        # Удаление всего, кроме букв, цифр и пробелов
        # Оставляем пробелы, чтобы разделять слова, но убираем пунктуацию
        text = re.sub(r'[^\w\s]', '', text)

        # Убираем лишние пробелы
        text = re.sub(r'\s+', ' ', text).strip()

        return text

    def add_products(self, raw_products):
        """Подготовка данных.Добавляем поле normalized_name."""
        for prod in raw_products:
            prod['normalized_name'] = self.normalize(prod['name'])
            self.products.append(prod)

    def levenshtein_distance(self, s1, s2):
        """
        Классический алгоритм вычисления расстояния Левенштейна.
        Возвращает количество операций редактирования для превращения s1 в s2.
        """
        if len(s1) < len(s2):
            return self.levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                # insertions, deletions, substitutions
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def search(self, query, limit=5):
        """
        Основной алгоритм поиска (Пункты 2-7 конспекта).
        """
        # 1. Нормализация запроса
        norm_query = self.normalize(query)
        if not norm_query:
            return []

        # 2. Поиск кандидатов

        query_words = norm_query.split()
        candidates = []

        for prod in self.products:
            prod_norm = prod['normalized_name']
            # Простая эвристика для отбора кандидатов:
            # Если хотя бы одно слово из запроса есть в названии товара
            is_candidate = any(word in prod_norm for word in query_words)

            # Если запрос короткий (1 слово), ищем точное вхождение подстроки
            if len(query_words) == 1 and query_words[0] in prod_norm:
                is_candidate = True

            # Или если запрос длинный, проверяем пересечение
            if len(query_words) > 1:
                # Считаем, сколько слов запроса совпало
                matches = sum(1 for w in query_words if w in prod_norm)
                if matches > 0:
                    is_candidate = True

            if is_candidate:
                candidates.append(prod)

        # 3. Точное ранжирование
        results = []
        for prod in candidates:
            # Считаем расстояние между нормализованным запросом и нормализованным названием
            dist = self.levenshtein_distance(norm_query, prod['normalized_name'])
            results.append({
                'id': prod['id'],  # Добавляем id товара
                'product': prod,
                'distance': dist
            })

        # 4. Сортировка результатов (по возрастанию расстояния)
        results.sort(key=lambda x: x['distance'])

        # 5. Обработка точных совпадений

        # Возвращаем топ-N
        return results[:limit]

if __name__ == "__main__":
    # База товаров (как в БД)
    raw_db_products = [
        {"id": 1, "name": "Apple iPhone 13 Pro Max 256GB"},
        {"id": 2, "name": "Apple iPhone 13 128GB"},
        {"id": 3, "name": "Samsung Galaxy S22 Ultra"},
        {"id": 4, "name": "Samsung Galaxy S21 FE"},
        {"id": 5, "name": "Xiaomi Redmi Note 11"},
        {"id": 6, "name": "Ноутбук ASUS VivoBook 15"},
        {"id": 7, "name": "Наушники Sony WH-1000XM4"},
        {"id": 8, "name": "Кофемашина DeLonghi Magnifica"},
        {"id": 9, "name": "Пылесос Dyson V15 Detect"},
        {"id": 10, "name": "Телевизор LG OLED55C1"},
    ]

    searcher = ProductSearcher()
    searcher.add_products(raw_db_products)

    # Тестовые запросы (с опечатками и разными формулировками)
    test_queries = [
        "айфон 13 про",
        "самсунг гелекси",
        "xiaomi redmi not 11",
        "sony wh 1000",
        "пылесос dyson v16",
        "iphone 13",
        "macbook pro"
    ]

    print(f"{'ID':<5} | {'Запрос':<20} | {'Найденный товар':<40} | {'Дистанция (Lev)'}")
    print("-" * 95)

    for q in test_queries:
        results = searcher.search(q, limit=3)
        if results:
            for i, res in enumerate(results):
                prefix = "    " if i > 0 else "-> "
                print(f"{prefix}{res['id']:<4} | {q:<20} | {res['product']['name']:<40} | {res['distance']}")
        else:
            print(f"-> {'-':<4} | {q:<20} | {'Ничего не найдено':<40} | -")
        print("-" * 95)