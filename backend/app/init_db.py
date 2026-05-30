import os
import sys
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from passlib.hash import pbkdf2_sha256

# Вспомогательные пути к SQL-файлам в родительском каталоге
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SCHEMA_PATH = os.path.join(BASE_DIR, "GigBoard_Appendix1_DB_Schema.sql")
TRIGGERS_PATH = os.path.join(BASE_DIR, "GigBoard_Appendix2_Triggers.sql")

# Параметры подключения к серверу PostgreSQL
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
        
        # 2. Вставляем площадки (venue), если их нет
        cursor.execute("SELECT COUNT(*) FROM venue")
        if cursor.fetchone()[0] == 0:
            venues = [
                ("Главный Зал КП", "ул. Ленина, д. 10", 300, "Большой концертный зал с профессиональной акустикой", "+7-999-111-22-33", "hall@gigboard.ru"),
                ("Малая сцена КП", "ул. Ленина, д. 10, оф. 2", 100, "Уютная площадка для акустических концертов и лекций", "+7-999-111-22-44", "club@gigboard.ru")
            ]
            for name, addr, cap, desc, ph, email in venues:
                cursor.execute("""
                    INSERT INTO venue (name, address, capacity, description, phone, email)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (name, addr, cap, desc, ph, email))
            print("Тестовые площадки добавлены.")
            
        # 3. Вставляем артистов (artist), если их нет
        cursor.execute("SELECT COUNT(*) FROM artist")
        if cursor.fetchone()[0] == 0:
            artists = [
                ("Рок-Группа 'Эхо'", "Рок", "Алексей Иванов", "+7-900-555-11-22", "echo_band@mail.ru", "Известная локальная рок-группа"),
                ("DJ Storm", "Электронная музыка", "Дмитрий Ветров", "+7-900-555-33-44", "dj_storm@yandex.ru", "Популярный диджей с клубными сетами"),
                ("Мария Чайковская (трибьют)", "Инди-поп", "Анна Смирнова", "+7-900-555-55-66", "anna_smir@gmail.com", "Акустический вечер инди-музыки")
            ]
            for name, genre, c_name, c_phone, c_email, desc in artists:
                cursor.execute("""
                    INSERT INTO artist (name, genre, contact_name, contact_phone, contact_email, description)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (name, genre, c_name, c_phone, c_email, desc))
            print("Тестовые артисты добавлены.")
            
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
