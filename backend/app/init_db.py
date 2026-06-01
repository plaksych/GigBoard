import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from passlib.hash import pbkdf2_sha256

# Вспомогательные пути к SQL-файлам в родительском каталоге
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCHEMA_PATH = os.path.join(BASE_DIR, "GigBoard_Appendix1_DB_Schema.sql")
TRIGGERS_PATH = os.path.join(BASE_DIR, "GigBoard_Appendix2_Triggers.sql")

import urllib.parse as urlparse

# Попробуем прочитать локальный .env файл, если он существует
env_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
if os.path.exists(env_path):
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, val = line.split("=", 1)
                os.environ[key.strip()] = val.strip()

# Параметры подключения к серверу PostgreSQL (по умолчанию "postgres")
db_url = os.getenv("DATABASE_URL")
if db_url:
    url = urlparse.urlparse(db_url)
    DB_HOST = url.hostname or "localhost"
    DB_PORT = str(url.port or "5432")
    DB_USER = url.username or "postgres"
    DB_PASSWORD = url.password or "postgres"
    DB_NAME = url.path.lstrip("/") or "gigboard"
else:
    DB_HOST = "localhost"
    DB_PORT = "5432"
    DB_USER = "postgres"
    DB_PASSWORD = "postgres"
    DB_NAME = "gigboard"

def get_pg_connection(db_name="postgres"):
    """Создает подключение к серверу PostgreSQL."""
    return psycopg2.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=db_name
    )

def create_database():
    """Создает базу данных gigboard, предварительно удалив старую, если она существует."""
    print("Подключение к PostgreSQL для проверки базы данных...")
    conn = get_pg_connection()
    conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
    cursor = conn.cursor()
    
    # Принудительно разрываем активные соединения с БД gigboard перед её удалением
    try:
        cursor.execute("""
            SELECT pg_terminate_backend(pg_stat_activity.pid)
            FROM pg_stat_activity
            WHERE pg_stat_activity.datname = %s
              AND pid <> pg_backend_pid();
        """, (DB_NAME,))
    except Exception as e:
        print(f"Предупреждение при закрытии активных сессий: {e}")
    
    cursor.execute("SELECT 1 FROM pg_catalog.pg_database WHERE datname = %s", (DB_NAME,))
    exists = cursor.fetchone()
    
    if exists:
        print(f"База данных '{DB_NAME}' найдена. Пересоздание для чистого импорта...")
        cursor.execute(f"DROP DATABASE {DB_NAME}")
        
    print(f"Создание базы данных '{DB_NAME}'...")
    cursor.execute(f"CREATE DATABASE {DB_NAME}")
    print(f"База данных '{DB_NAME}' успешно создана.")
        
    cursor.close()
    conn.close()

def run_sql_file(conn, file_path):
    """Выполняет SQL-файл на указанном подключении с поддержкой разных кодировок."""
    print(f"Выполнение SQL-скрипта: {os.path.basename(file_path)}...")
    
    # Попытка чтения в utf-8, затем в cp1251
    sql_content = ""
    for encoding in ("utf-8", "cp1251"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                sql_content = f.read()
            break
        except UnicodeDecodeError:
            continue
            
    if not sql_content:
        raise ValueError(f"Не удалось прочитать файл {file_path} ни в utf-8, ни в cp1251")
    
    cursor = conn.cursor()
    try:
        cursor.execute(sql_content)
        conn.commit()
        print(f"Скрипт {os.path.basename(file_path)} успешно выполнен.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка выполнения {os.path.basename(file_path)}: {e}")
        raise e
    finally:
        cursor.close()

def create_user_table(conn):
    """Создает таблицу пользователей для авторизации, так как ее нет в исходной схеме."""
    print("Создание таблицы app_user для аутентификации...")
    cursor = conn.cursor()
    create_table_sql = """
    CREATE TABLE IF NOT EXISTS app_user (
        user_id SERIAL PRIMARY KEY,
        username VARCHAR(100) UNIQUE NOT NULL,
        hashed_password VARCHAR(255) NOT NULL,
        role VARCHAR(50) NOT NULL CHECK (role IN ('organizer', 'manager', 'cashier', 'tech_director')),
        created_at TIMESTAMP DEFAULT NOW()
    );
    """
    try:
        cursor.execute(create_table_sql)
        conn.commit()
        print("Таблица app_user создана/проверена.")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка создания таблицы app_user: {e}")
        raise e
    finally:
        cursor.close()

def seed_data(conn):
    """Наполняет базу данных демонстрационными данными для тестирования."""
    print("Заполнение базы данных демонстрационными данными...")
    cursor = conn.cursor()
    
    # Хеши паролей для демонстрационных пользователей (пароль равен имени роли)
    users = [
        ("admin", pbkdf2_sha256.hash("admin"), "organizer"),
        ("manager1", pbkdf2_sha256.hash("manager"), "manager"),
        ("cashier1", pbkdf2_sha256.hash("cashier"), "cashier"),
        ("tech1", pbkdf2_sha256.hash("tech"), "tech_director")
    ]
    
    try:
        # 1. Вставляем пользователей
        for username, pwd, role in users:
            cursor.execute("""
                INSERT INTO app_user (username, hashed_password, role)
                VALUES (%s, %s, %s)
                ON CONFLICT (username) DO NOTHING
            """, (username, pwd, role))
        print("Тестовые пользователи добавлены.")

        # 2. Вставляем площадки (venue) - теперь ровно 3 зала концертного комплекса
        cursor.execute("SELECT COUNT(*) FROM venue")
        if cursor.fetchone()[0] == 0:
            venues = [
                ("Главная сцена", "ул. Ленина, д. 10", 300, "Большой зал с профессиональным линейным массивом и динамическим светом", "+7-999-111-22-33", "main@gigboard.ru"),
                ("Малый зал", "ул. Ленина, д. 10, оф. 2", 120, "Камерный зал для акустических выступлений, джазовых вечеров и лекций", "+7-999-111-22-44", "small@gigboard.ru"),
                ("Акустический холл", "ул. Мира, д. 12", 60, "Зал с уникальной акустической архитектурой для классической музыки", "+7-999-111-22-55", "acoustic@gigboard.ru")
            ]
            for name, addr, cap, desc, ph, email in venues:
                cursor.execute("""
                    INSERT INTO venue (name, address, capacity, description, phone, email)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (name, addr, cap, desc, ph, email))
            print("Тестовые площадки добавлены (всего 3).")
            
        # 3. Вставляем артистов (artist) - генерируем 100 реалистичных имен
        cursor.execute("SELECT COUNT(*) FROM artist")
        if cursor.fetchone()[0] == 0:
            artists = [
                ("Рок-Группа 'Эхо'", "Рок", "Алексей Иванов", "+7-900-555-11-22", "echo_band@mail.ru", "Известная локальная рок-группа"),
                ("DJ Storm", "Электронная музыка", "Дмитрий Ветров", "+7-900-555-33-44", "dj_storm@yandex.ru", "Популярный диджей с клубными сетами"),
                ("Мария Чайковская (трибьют)", "Инди-поп", "Анна Смирнова", "+7-900-555-55-66", "anna_smir@gmail.com", "Акустический вечер инди-музыки"),
                ("Симфонический оркестр ЛГТУ", "Классика", "Павел Соболев", "+7-900-555-77-88", "orchestra@lgtu.ru", "Студенческий симфонический оркестр"),
                ("Metal Force", "Метал", "Сергей Громов", "+7-900-555-99-00", "metal_force@rock.ru", "Хеви-метал коллектив")
            ]
            
            rock_adjectives = ["Красный", "Черный", "Железный", "Северный", "Стальной", "Дикий", "Ночной", "Белый", "Свободный", "Громкий", "Вечный", "Огненный", "Ледяной", "Каменный", "Быстрый"]
            rock_nouns = ["Ветер", "Обелиск", "Удар", "Импульс", "Гром", "Пламя", "Кристалл", "Авангард", "Вектор", "Спектр", "Мираж", "Орион", "Ангел", "Резерв", "Сигнал"]
            
            pop_first = ["Алена", "Ирина", "Елена", "Дмитрий", "Сергей", "Мария", "Анна", "Павел", "Ольга", "Михаил", "Светлана", "Артем", "Наталья", "Денис", "Юлия"]
            pop_last = ["Швец (трибьют)", "Темникова (кавер)", "Савичева (кавер)", "Билан (кавер)", "Лазарев (кавер)", "Zivert (трибьют)", "Агутин (кавер)", "МакSим (трибьют)", "Монеточка (трибьют)", "Дорн (кавер)"]
            
            for i in range(6, 101):
                genre_idx = i % 4
                if genre_idx == 0:
                    name = f"Рок-группа '{rock_adjectives[i % len(rock_adjectives)]} {rock_nouns[(i // 2) % len(rock_nouns)]}'"
                    genre = "Рок"
                    contact = f"Алексей {rock_nouns[i % len(rock_nouns)]}ов"
                    desc = f"Драйвовый рок-коллектив, исполняющий авторские треки и каверы на легендарные хиты."
                elif genre_idx == 1:
                    name = f"{pop_first[i % len(pop_first)]} {pop_last[(i // 3) % len(pop_last)]}"
                    genre = "Инди-поп"
                    contact = f"{pop_first[i % len(pop_first)]} Смирнова"
                    desc = f"Камерный инди-поп проект с чувственным вокалом и акустическими аранжировками."
                elif genre_idx == 2:
                    name = f"DJ {rock_nouns[i % len(rock_nouns)]}"
                    genre = "Электронная музыка"
                    contact = f"Дмитрий {rock_nouns[i % len(rock_nouns)]}ин"
                    desc = f"Диджей и саунд-продюсер с уникальным звучанием в стиле хаус и техно."
                else:
                    name = f"Джазовый квартет '{rock_nouns[i % len(rock_nouns)]}'" if i % 2 == 0 else f"Камерный ансамбль '{rock_adjectives[i % len(rock_adjectives)]}'"
                    genre = "Классика" if i % 2 != 0 else "Джаз"
                    contact = f"Павел {pop_first[i % len(pop_first)]}ов"
                    desc = f"Инструментальный коллектив, исполняющий изысканные импровизации и шедевры мировой музыки."
                    
                phone = f"+7-900-555-{i:04d}"
                email = f"artist_{i}@gigboard.ru"
                artists.append((name, genre, contact, phone, email, desc))
                
            for name, genre, c_name, c_phone, c_email, desc in artists:
                cursor.execute("""
                    INSERT INTO artist (name, genre, contact_name, contact_phone, contact_email, description)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (name, genre, c_name, c_phone, c_email, desc))
            print("Тестовые артисты добавлены (всего 100).")

        # 4. Вставляем мероприятия (event) - генерируем 100 реалистичных названий событий
        cursor.execute("SELECT COUNT(*) FROM event")
        if cursor.fetchone()[0] == 0:
            events = [
                ("Рок-Концерт группы Эхо", "2026-06-05 19:00:00", "Концерт", "confirmed", 150000.00, "Большой сольный концерт рок-группы", 1),
                ("DJ Storm Club Set", "2026-06-12 22:00:00", "Вечеринка", "planned", 80000.00, "Ночной диджей-сет", 1),
                ("Вечер инди-музыки (Акустика)", "2026-06-18 20:00:00", "Концерт", "planned", 35000.00, "Ламповый вечер акустической музыки", 2),
                ("Лекция 'История винила'", "2026-06-25 18:00:00", "Лекция", "draft", 15000.00, "Лекция об истории создания виниловых пластинок", 2),
                ("Симфонический вечер ЛГТУ", "2026-05-15 18:30:00", "Концерт", "confirmed", 120000.00, "Классические шедевры в исполнении оркестра", 1),
                ("Сольный концерт Metal Force", "2026-06-20 20:00:00", "Концерт", "confirmed", 100000.00, "Большой сольный концерт в стиле хеви-метал", 1),
                ("DJ Storm Space Party", "2026-05-10 22:00:00", "Вечеринка", "confirmed", 50000.00, "Тематическая космическая дискотека", 2),
                ("Акустический вечер инди-музыки", "2026-04-18 19:30:00", "Концерт", "confirmed", 30000.00, "Уютный ламповый акустический вечер", 2),
                ("Фестиваль тяжелой музыки 'Наш Рок'", "2026-07-02 16:00:00", "Фестиваль", "planned", 200000.00, "Ежегодный рок-фестиваль местных групп", 1)
            ]
            
            from datetime import datetime
            completed_event_titles = ["Симфонический вечер ЛГТУ", "DJ Storm Space Party", "Акустический вечер инди-музыки"]
            
            for i in range(1, 92):
                art_idx = i + 9
                artist_name = artists[art_idx - 1][0]
                artist_genre = artists[art_idx - 1][1]
                
                if artist_genre == "Рок":
                    title = f"Рок-концерт {artist_name}" if i % 2 == 0 else f"Выступление группы {artist_name}"
                    et = "Концерт"
                    v_id = 1
                elif artist_genre == "Инди-поп":
                    title = f"Сольный концерт {artist_name}" if i % 2 == 0 else f"Акустический вечер: {artist_name}"
                    et = "Концерт"
                    v_id = 2
                elif artist_genre == "Электронная музыка":
                    title = f"Клубный сет: {artist_name}" if i % 2 == 0 else f"Электронная вечеринка {artist_name}"
                    et = "Вечеринка"
                    v_id = 1 if i % 2 == 0 else 2
                else: # Классика / Джаз
                    title = f"Творческий джем-сейшн: {artist_name}" if artist_genre == "Джаз" else f"Вечер классики: {artist_name}"
                    et = "Концерт"
                    v_id = 3
                
                year = 2025 if i <= 50 else 2026
                month = (i % 12) + 1
                day = (i % 28) + 1
                hour = 18 + (i % 4)
                dt_str = f"{year:04d}-{month:02d}-{day:02d} {hour:02d}:00:00"
                
                event_date_dt = datetime.strptime(dt_str, "%Y-%m-%d %H:%M:%S")
                now_dt = datetime(2026, 5, 30, 5, 0, 0)
                
                if event_date_dt < now_dt:
                    status = "confirmed"
                    completed_event_titles.append(title)
                else:
                    status = "planned" if i % 3 != 0 else "draft"
                    
                budget = 10000.00 * (1 + (i % 20))
                desc = f"Концертный вечер с участием {artist_name}. Профессиональный живой звук, отличный свет и незабываемая атмосфера концертного комплекса."
                events.append((title, dt_str, et, status, budget, desc, v_id))
                
            for title, dt, et, status, budget, desc, v_id in events:
                cursor.execute("""
                    INSERT INTO event (title, event_date, event_type, status, budget, description, venue_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (title, dt, et, status, budget, desc, v_id))
            print("Тестовые мероприятия добавлены (всего 100).")

        # 5. Вставляем бронирования (booking) - с реалистичными примечаниями
        cursor.execute("SELECT COUNT(*) FROM booking")
        if cursor.fetchone()[0] == 0:
            bookings = [
                (120000.00, "confirmed", "2026-05-10", "Договор подписан, предоплата 50% внесена.", 1, 1), 
                (60000.00, "negotiation", "2026-05-12", "Согласование технического райдера в процессе.", 2, 2), 
                (25000.00, "negotiation", "2026-05-14", "Ожидаем подтверждения свободных дат от менеджера артиста.", 3, 3), 
                (90000.00, "confirmed", "2026-05-01", "Благотворительное выступление, оплата аренды зала.", 1, 4), # Оркестр
                (100000.00, "confirmed", "2026-05-11", "Договор на стадии подписания сторонами.", 6, 5), 
                (50000.00, "confirmed", "2026-04-20", "Предоплата 100% получена.", 7, 2), 
                (30000.00, "confirmed", "2026-04-01", "Оплачено полностью по договору.", 8, 3), 
                (150000.00, "confirmed", "2026-05-15", "Договор подписан, артист выступает хедлайнером.", 9, 1), 
                (100000.00, "confirmed", "2026-05-16", "Договор подписан, участник сборного фестиваля.", 9, 5)
            ]
            
            booked_events = {1, 2, 3, 5, 6, 7, 8, 9}
            for event_id in range(1, 101):
                if event_id in booked_events:
                    continue
                artist_id = (event_id % 100) + 1
                artist_name = artists[artist_id - 1][0]
                event_title = events[event_id - 1][0]
                fee = 15000.00 * (1 + (event_id % 10))
                status = "confirmed" if event_id <= 50 else "negotiation"
                notes = f"Официальный контракт с артистом {artist_name} на участие в мероприятии '{event_title}'. Все условия согласованы."
                b_date = "2026-01-01"
                bookings.append((fee, status, b_date, notes, event_id, artist_id))
                
            for fee, status, b_date, notes, e_id, a_id in bookings:
                cursor.execute("""
                    INSERT INTO booking (fee, status, booking_date, notes, event_id, artist_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (fee, status, b_date, notes, e_id, a_id))
            print("Тестовые бронирования добавлены (всего 100).")

        # 6. Вставляем технические райдеры (technical_rider) - детально под каждый жанр
        cursor.execute("SELECT COUNT(*) FROM technical_rider")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT booking_id, event_id, artist_id FROM booking ORDER BY booking_id")
            db_bookings = cursor.fetchall()
            
            riders_dict = {
                1: """ЗВУКОВОЙ РАЙДЕР:
- Порталы: d&b audiotechnik или L-Acoustics мощностью не менее 10 кВт.
- Мониторы: 4 сценических монитора (линии 1-4) мощностью 500 Вт каждый.
- Микрофоны: 3x Shure SM58 (вокал), 2x Shure SM57 (гитары), 1x AKG D112 (бас-бочка).
- Комбики: 1x Marshall DSL40 (гитара), 1x Ampeg SVT-450H (бас).
- Микшерный пульт: Behringer X32 или Midas M32.

СВЕТОВОЙ РАЙДЕР:
- 8 вращающихся голов LED Wash на задней ферме.
- 6 вращающихся голов LED Spot.
- Generator тумана (хейзер) с DMX управлением.""",
                2: """DJ РАЙДЕР:
- 2x Pioneer CDJ-2000 Nexus 2 проигрывателя.
- 1x Pioneer DJM-900 Nexus 2 микшерный пульт.
- Активная мониторная акустика на сцене возле диджей-стола.""",
                3: """АКУСТИЧЕСКИЙ РАЙДЕР:
- 1 вокальный микрофон Neumann KMS 105 или Shure KSM9.
- 1 активный DI-box (Radial J48) для подключения акустической гитары.
- 1 DI-box для клавишных (стереоподключение).
- Сценический мониторинг: 2 независимые линии мониторов (L+R).""",
                4: """ТЕХНИЧЕСКИЙ РАЙДЕР:
- 45 стульев оркестровых (черные, без подлокотников).
- 45 пюпитров с индивидуальной диодной подсветкой.
- 1 дирижерский пульт и высокая подставка для дирижера.
- 2 конденсаторных микрофона-пушки для общей подзвучки сцены (стереопара).
- 1 радиомикрофон Shure QLXD/SM58 для ведущего конферанса.""",
                5: """ТЕХНИЧЕСКИЙ РАЙДЕР METAL FORCE:
- Акустическая система порталов: не менее 15 кВт.
- Ударная установка: Tama Starclassic (бас-бочка 22", томы 10", 12", 16", стойки под тарелки - 5 шт, стойка под хай-хэт, стул).
- Басовый стек: Ampeg SVT-810E + Ampeg SVT-CL.
- Гитарный стек 1: Marshall JCM800 + кабинет Marshall 1960A.
- Гитарный стек 2: Mesa Boogie Dual Rectifier + кабинет Mesa 4x12.
- Мониторная система: 6 независимых мониторных линий на сцене.
- Микрофоны для барабанов: Shure Beta 52A, Sennheiser e904 (3 шт), Rode NT5 (2 шт).""",
                6: """DJ РАЙДЕР:
- DJ-стол высотой 95-100 см, устойчивый к вибрациям.
- 2x Pioneer CDJ-3000 (или CDJ-2000 NXS2).
- 1x Pioneer DJM-A9 (или DJM-900 NXS2).
- Мониторы: 2 активные колонки (например, Pioneer VM-80) на уровне ушей DJ, с раздельным регулятором громкости.""",
                7: """АКУСТИЧЕСКИЙ РАЙДЕР:
- 1 вокальный микрофон Neumann KMS 105 или Shure KSM9.
- 1 активный DI-box (Radial J48) для подключения акустической гитары.
- 1 DI-box для клавишных (стереоподключение).
- Белая рояльная банкетка или стул без спинки.
- Сценический мониторинг: 2 линии мониторов (L+R).""",
                8: """ФЕСТИВАЛЬНЫЙ РАЙДЕР:
- Быстрый перекоммутационный патч.
- 3 вокальные радиосистемы Shure QLXD24/B58.
- 2 инструментальных микрофона Shure SM57.
- Общий бэклайн фестиваля (барабаны, кабинеты) согласован.""",
                9: """ФЕСТИВАЛЬНЫЙ РАЙДЕР (Metal Force):
- Собственные гитарные процессоры Kemper Profiler Stage (выход XLR напрямую в пульт).
- Ударная установка фестиваля с нашими тарелками и малым барабаном.
- 1 вокальная радиосистема Shure UR4D/SM58."""
            }
            
            for b_id, e_id, a_id in db_bookings:
                if b_id in riders_dict:
                    req = riders_dict[b_id]
                else:
                    artist_name = artists[a_id - 1][0]
                    artist_genre = artists[a_id - 1][1]
                    
                    if artist_genre == "Рок":
                        req = f"""ТЕХНИЧЕСКИЙ РАЙДЕР ДЛЯ {artist_name.upper()}:
- Акустическая система порталов: не менее 10 кВт.
- Ударная установка: Tama или Pearl (бас-бочка, 2 тома, напольный том, стойки под тарелки).
- Басовый комбоусилитель: Ampeg или Hartke 400 Вт.
- Гитарный стек: Marshall DSL100 с кабинетом 1960А.
- Вокальные микрофоны: 3x Shure SM58 на стойках.
- Мониторы: 4 раздельные линии мониторинга на сцене."""
                    elif artist_genre == "Инди-поп":
                        req = f"""АКУСТИЧЕСКИЙ РАЙДЕР ДЛЯ {artist_name.upper()}:
- Вокальный микрофон: Shure Beta 87A или Neumann KMS105.
- Подключение акустической гитары: 1x DI-box (Radial или BSS).
- Подключение клавишных: 2x DI-box (стереопара).
- Мониторинг: 2 линии (L/R) на сцене или радиосистема In-Ear."""
                    elif artist_genre == "Электронная музыка":
                        req = f"""DJ РАЙДЕР ДЛЯ {artist_name.upper()}:
- 2x Pioneer CDJ-2000 Nexus 2 проигрывателя.
- 1x Pioneer DJM-900 Nexus 2 микшерный пульт.
- Сценические активные мониторы: 2 шт, установленные по бокам от диджей-стола."""
                    else: # Джаз / Классика
                        req = f"""РАЙДЕР ДЛЯ {artist_name.upper()}:
- Конденсаторные микрофоны-пушки для подзвучки инструментов: 2-4 шт.
- Пюпитры для нот с подсветкой: по числу участников.
- 1 радиомикрофон для конферанса и общения со зрителями."""
                
                cursor.execute("""
                    INSERT INTO technical_rider (requirements, booking_id)
                    VALUES (%s, %s)
                """, (req, b_id))
            print("Технические райдеры добавлены (всего 100).")

        # 7. Вставляем оборудование площадок (equipment) - распределяем по 3 залам
        cursor.execute("SELECT COUNT(*) FROM equipment")
        if cursor.fetchone()[0] == 0:
            equipments = [
                ("Акустическая система JBL PRX815", "Звук", "available", "own", "Активная колонка 1500 Вт", 0.00, 1),
                ("Микрофон Shure SM58", "Звук", "available", "own", "Динамический вокальный микрофон", 0.00, 1),
                ("Гитарный усилитель Marshall DSL40", "Звук", "available", "own", "Ламповый комбоусилитель 40 Вт", 0.00, 1),
                ("Световая голова LED Wash 19x15", "Свет", "available", "own", "Вращающаяся светодиодная голова", 0.00, 1),
                ("DJ-микшер Pioneer DJM-900", "Звук", "available", "own", "Профессиональный DJ микшер", 0.00, 2),
                ("Активный монитор Yamaha DXR12", "Звук", "available", "own", "Сценический монитор 1100 Вт", 0.00, 2),
                ("Светодиодный прожектор LED PAR 18x12", "Свет", "available", "own", "Заливающий прожектор", 0.00, 2),
                ("Проводной микрофон Sennheiser e835", "Звук", "maintenance", "own", "В ремонте разъем XLR", 0.00, 1),
                ("Световая голова LED Spot 150W", "Свет", "available", "own", "Вращающаяся голова направленного света", 0.00, 1),
                ("Ударная установка Tama Superstar", "Сцена", "available", "own", "Акустические барабаны, комплект стоек", 0.00, 1),
                ("Басовый усилитель Ampeg SVT-450H", "Звук", "available", "own", "Транзисторная басовая голова", 0.00, 1),
                ("Радиосистема Shure QLXD24/SM58", "Звук", "available", "own", "Цифровая вокальная радиосистема", 0.00, 1),
                ("Стейджбокс Midas DL32", "Звук", "available", "own", "Цифровой стейджбокс 32 входа / 16 выходов", 0.00, 1),
                ("Дым-машина Antari Z-1020", "Сцена", "available", "own", "Вертикальный генератор дыма", 0.00, 2)
            ]
            
            eq_names = [
                ("Микрофон Shure SM57", "Звук", "available", "own", "Инструментальный микрофон"),
                ("Активный сабвуфер JBL PRX818XLFW", "Звук", "available", "own", "Активный сабвуфер 1500 Вт"),
                ("Микшерный пульт Behringer X32", "Звук", "available", "own", "Цифровой микшерный пульт 32 канала"),
                ("Вращающаяся голова Spot 250W", "Свет", "available", "own", "Мощный световой прибор"),
                ("Прожектор светодиодный PAR-64", "Свет", "available", "own", "Заливающий свет RGBW"),
                ("Гитарный кабинет Orange PPC412", "Звук", "available", "own", "Гитарный кабинет 4х12"),
                ("Басовый кабинет Ampeg SVT-810E", "Звук", "available", "own", "Мощный басовый кабинет"),
                ("Сценический подиум 2х1м", "Сцена", "available", "own", "Мобильный сценический элемент"),
                ("Микрофонная стойка журавль", "Сцена", "available", "own", "Регулируемая стойка"),
                ("Кабель XLR-XLR 10м", "Сцена", "available", "own", "Микрофонный коммутационный кабель")
            ]
            
            for i in range(1, 87):
                template = eq_names[i % len(eq_names)]
                name = f"{template[0]} #{i}"
                eq_type = template[1]
                status = "available" if i % 10 != 0 else "maintenance"
                ownership = "own" if i % 5 != 0 else "rented"
                cost = 0.00 if ownership == "own" else float(1500.00 + (i % 5) * 500.00)
                desc = template[4]
                v_id = (i % 3) + 1
                equipments.append((name, eq_type, status, ownership, desc, cost, v_id))
                
            for name, eq_type, status, own, desc, cost, v_id in equipments:
                cursor.execute("""
                    INSERT INTO equipment (name, type, status, ownership, description, cost, venue_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (name, eq_type, status, own, desc, cost, v_id))
            print("Тестовое оборудование добавлено (всего 100).")

        # 7.5. Вставляем позиции райдера (rider_equipment)
        cursor.execute("SELECT COUNT(*) FROM rider_equipment")
        if cursor.fetchone()[0] == 0:
            cursor.execute("SELECT rider_id FROM technical_rider ORDER BY rider_id")
            riders = [r[0] for r in cursor.fetchall()]
            
            cursor.execute("SELECT equipment_id FROM equipment ORDER BY equipment_id")
            equipments_list = [eq[0] for eq in cursor.fetchall()]
            
            if riders and equipments_list:
                rider_eqs = []
                for idx, r_id in enumerate(riders):
                    eq_idx1 = idx % len(equipments_list)
                    eq_idx2 = (idx + 1) % len(equipments_list)
                    
                    rider_eqs.append((r_id, equipments_list[eq_idx1], 1, True, "Основной комплект"))
                    rider_eqs.append((r_id, equipments_list[eq_idx2], 2, idx % 3 != 0, "Дополнительно"))
                    
                for r_id, eq_id, qty, is_prov, notes in rider_eqs:
                    cursor.execute("""
                        INSERT INTO rider_equipment (rider_id, equipment_id, quantity, is_provided, notes)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (rider_id, equipment_id) DO NOTHING
                    """, (r_id, eq_id, qty, is_prov, notes))
                print("Связи райдер-оборудование (rider_equipment) добавлены (всего 200).")

        # 8. Вставляем персонал (staff) - с русскими именами
        cursor.execute("SELECT COUNT(*) FROM staff")
        if cursor.fetchone()[0] == 0:
            staff_members = [
                ("Соколов Артем Дмитриевич", "Звукорежиссер", "+7-915-222-33-44", "artem@gigboard.ru", 5000.00),
                ("Кузнецова Ольга Игоревна", "Светооператор", "+7-915-333-44-55", "olga@gigboard.ru", 4000.00),
                ("Морозов Игорь Сергеевич", "Стейдж-менеджер", "+7-915-444-55-66", "igor@gigboard.ru", 4500.00),
                ("Волков Дмитрий Петрович", "Охранник", "+7-915-555-66-77", "dmitry@gigboard.ru", 3000.00),
                ("Козлов Александр Валерьевич", "Монтажник", "+7-915-666-77-88", "alex@gigboard.ru", 3500.00),
                ("Павлова Елена Викторовна", "Администратор", "+7-915-777-88-99", "elena@gigboard.ru", 4000.00)
            ]
            
            staff_names_first = ["Михаил", "Игорь", "Николай", "Денис", "Павел", "Виталий", "Олег", "Евгений", "Анна", "Светлана", "Екатерина", "Мария"]
            staff_names_last = ["Иванов", "Сидоров", "Лебедев", "Козлов", "Морозов", "Степанов", "Новиков", "Орлов", "Киселев", "Павлов"]
            staff_patro = ["Алексеевич", "Сергеевич", "Дмитриевич", "Игоревич", "Владимирович", "Иванович", "Николаевич", "Петрович"]
            roles = ["Звукорежиссер", "Светооператор", "Стейдж-менеджер", "Охранник", "Монтажник", "Администратор"]
            
            for i in range(1, 95):
                name = f"{staff_names_last[i % len(staff_names_last)]} {staff_names_first[i % len(staff_names_first)]} {staff_patro[i % len(staff_patro)]}"
                role = roles[i % len(roles)]
                phone = f"+7-915-888-{i:04d}"
                email = f"staff_{i}@gigboard.ru"
                rate = float(3000.00 + (i % 6) * 1000.00)
                staff_members.append((name, role, phone, email, rate))
                
            for name, role, phone, email, rate in staff_members:
                cursor.execute("""
                    INSERT INTO staff (full_name, role, phone, email, rate)
                    VALUES (%s, %s, %s, %s, %s)
                """, (name, role, phone, email, rate))
            print("Тестовый персонал добавлен (всего 100).")

        # 9. Назначаем персонал на смены (staff_assignment) - с реалистичными ролями
        cursor.execute("SELECT COUNT(*) FROM staff_assignment")
        if cursor.fetchone()[0] == 0:
            assignments = []
            roles_at_event = ["Старший звукорежиссер", "Светоинженер сцены", "Стейдж-менеджер", "Дежурный техник", "Администратор зала", "Сотрудник охраны"]
            
            for event_id in range(1, 101):
                for j in range(1, 3):
                    staff_id = ((event_id + j * 17) % 100) + 1
                    role_at_event = roles_at_event[(event_id + j) % len(roles_at_event)]
                    rate = 3000.00 + (event_id % 4) * 1000.00
                    assignments.append((role_at_event, rate, event_id, staff_id))
                    
            for role, rate, e_id, s_id in assignments:
                cursor.execute("""
                    INSERT INTO staff_assignment (role_at_event, rate, event_id, staff_id)
                    VALUES (%s, %s, %s, %s)
                """, (role, rate, e_id, s_id))
            print("Назначения персонала добавлены (всего 200).")

        # 10. Вставляем расходы по мероприятиям (expense) - с реалистичными описаниями
        cursor.execute("SELECT COUNT(*) FROM expense")
        if cursor.fetchone()[0] == 0:
            expenses = []
            
            for event_id in range(1, 101):
                event_title = events[event_id - 1][0]
                expenses.append(("Реклама", 5000.00 + (event_id % 10) * 1000.00, f"Таргетированная реклама VK и печать афиш для: {event_title}", "2026-01-01", event_id))
                expenses.append(("Аренда оборудования", 8000.00 + (event_id % 5) * 2000.00, f"Аренда дополнительного бэклайна и спецэффектов для: {event_title}", "2026-01-01", event_id))
                
            for cat, amount, desc, exp_date, e_id in expenses:
                cursor.execute("""
                    INSERT INTO expense (category, amount, description, expense_date, event_id)
                    VALUES (%s, %s, %s, %s, %s)
                """, (cat, amount, desc, exp_date, e_id))
            print("Тестовые расходы добавлены (всего 200).")

        # 11. Вставляем билеты (ticket) для создания финансового оборота - с русскими ФИО покупателей
        cursor.execute("SELECT COUNT(*) FROM ticket")
        if cursor.fetchone()[0] == 0:
            buyer_names_first = ["Александр", "Сергей", "Дмитрий", "Елена", "Ольга", "Ирина", "Андрей", "Михаил", "Татьяна", "Наталья", "Владимир", "Анна"]
            buyer_names_last = ["Иванов", "Петров", "Смирнов", "Кузнецов", "Попов", "Васильев", "Соколов", "Новиков", "Федоров", "Морозов", "Волков", "Соловьев"]
            
            for event_id in range(1, 101):
                price_sold = 500.00 + (event_id % 5) * 100.00
                price_free = 500.00 + (event_id % 5) * 100.00
                
                # 25 проданных
                for i in range(1, 26):
                    buyer_idx = (event_id * i) % len(buyer_names_first)
                    buyer_last_idx = (event_id + i) % len(buyer_names_last)
                    is_female = buyer_names_first[buyer_idx][-1] in ["а", "я", "и"]
                    last_name = buyer_names_last[buyer_last_idx]
                    if is_female and last_name[-2:] == "ov":
                        last_name += "a"
                    elif is_female and last_name[-2:] == "ev":
                        last_name += "a"
                    elif is_female and last_name[-2:] == "in":
                        last_name += "a"
                    elif is_female and last_name[-2:] == "ов":
                        last_name += "а"
                    elif is_female and last_name[-2:] == "ев":
                        last_name += "а"
                    elif is_female and last_name[-2:] == "ин":
                        last_name += "а"
                        
                    buyer_name = f"{last_name} {buyer_names_first[buyer_idx]}"
                    
                    cursor.execute("""
                        INSERT INTO ticket (category, price, status, buyer_name, buyer_phone, sold_at, event_id)
                        VALUES (%s, %s, 'sold', %s, '+7-920-555-' || LPAD(%s::text, 4, '0'), NOW() - INTERVAL '2 days', %s)
                    """, ("Танцпол" if i <= 20 else "VIP", price_sold if i <= 20 else price_sold * 2, buyer_name, f"{event_id}{i}", event_id))
                
                # 10 свободных
                for i in range(1, 11):
                    cursor.execute("""
                        INSERT INTO ticket (category, price, status, event_id)
                        VALUES (%s, %s, 'free', %s)
                    """, ("Танцпол", price_free, event_id))
            print("Тестовые билеты успешно добавлены (всего 3500).")

        # 12. Обновляем статус завершенных мероприятий
        cursor.execute("""
            UPDATE event
            SET status = 'completed'
            WHERE title = ANY(%s)
        """, (completed_event_titles,))
        print("Завершенные мероприятия переведены в статус completed.")

        conn.commit()
        print("База данных успешно наполнена начальными данными!")
    except Exception as e:
        conn.rollback()
        print(f"Ошибка заполнения данных: {e}")
        raise e
    finally:
        cursor.close()

def main():
    try:
        # Создаем БД
        create_database()
        
        # Подключаемся непосредственно к созданной базе данных
        conn = get_pg_connection(DB_NAME)
        
        # Выполняем скрипт схемы
        if os.path.exists(SCHEMA_PATH):
            run_sql_file(conn, SCHEMA_PATH)
        else:
            print(f"Критическая ошибка: Файл схемы не найден по пути: {SCHEMA_PATH}")
            sys.exit(1)
            
        # Выполняем скрипт триггеров
        if os.path.exists(TRIGGERS_PATH):
            run_sql_file(conn, TRIGGERS_PATH)
        else:
            print(f"Критическая ошибка: Файл триггеров не найден по пути: {TRIGGERS_PATH}")
            sys.exit(1)
            
        # Создаем дополнительную таблицу пользователей
        create_user_table(conn)
        
        # Наполняем тестовыми данными
        seed_data(conn)
        
        conn.close()
        print("\nИнициализация базы данных завершена успешно!")
    except Exception as e:
        print(f"\nКритическая ошибка во время инициализации: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
