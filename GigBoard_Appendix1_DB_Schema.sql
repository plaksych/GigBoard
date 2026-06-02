-- ============================================================
-- GigBoard — SQL-скрипт создания структуры БД
-- СУБД: PostgreSQL 15+
-- ============================================================

-- Расширение для UUID (если нужно)
-- CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================================
-- 1. VENUE — Площадка
-- ============================================================
CREATE TABLE venue (
    id_venue    SERIAL PRIMARY KEY,
    name        VARCHAR(200) NOT NULL,
    address     VARCHAR(500) NOT NULL,
    capacity    INTEGER NOT NULL CHECK (capacity > 0),
    description TEXT,
    phone       VARCHAR(30),
    email       VARCHAR(150),
    created_at  TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 2. ARTIST — Артист
-- ============================================================
CREATE TABLE artist (
    id_artist     SERIAL PRIMARY KEY,
    name          VARCHAR(200) NOT NULL,
    genre         VARCHAR(100),
    contact_name  VARCHAR(200),
    contact_phone VARCHAR(30),
    contact_email VARCHAR(150),
    description   TEXT,
    created_at    TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 3. EVENT — Мероприятие
-- ============================================================
CREATE TABLE event (
    id_event   SERIAL PRIMARY KEY,
    title      VARCHAR(300) NOT NULL,
    event_date TIMESTAMP NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    status     VARCHAR(50) NOT NULL DEFAULT 'draft'
               CHECK (status IN ('draft','planned','confirmed','completed','cancelled')),
    budget     NUMERIC(12,2),
    description TEXT,
    id_venue   INTEGER NOT NULL REFERENCES venue(id_venue) ON DELETE RESTRICT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 4. BOOKING — Бронирование артиста
-- ============================================================
CREATE TABLE booking (
    id_booking   SERIAL PRIMARY KEY,
    fee          NUMERIC(12,2),
    status       VARCHAR(50) NOT NULL DEFAULT 'negotiation'
                 CHECK (status IN ('negotiation','confirmed','cancelled')),
    booking_date DATE NOT NULL DEFAULT CURRENT_DATE,
    notes        TEXT,
    id_event     INTEGER NOT NULL REFERENCES event(id_event) ON DELETE CASCADE,
    id_artist    INTEGER NOT NULL REFERENCES artist(id_artist) ON DELETE RESTRICT,
    created_at   TIMESTAMP DEFAULT NOW(),
    UNIQUE (id_event, id_artist)
);

-- ============================================================
-- 5. TECHNICAL_RIDER — Технический райдер
-- ============================================================
CREATE TABLE technical_rider (
    id_rider     SERIAL PRIMARY KEY,
    requirements TEXT NOT NULL,
    created_at   TIMESTAMP DEFAULT NOW(),
    updated_at   TIMESTAMP DEFAULT NOW(),
    id_booking   INTEGER NOT NULL UNIQUE REFERENCES booking(id_booking) ON DELETE CASCADE
);

-- ============================================================
-- 6. EQUIPMENT — Оборудование площадки
-- ============================================================
CREATE TABLE equipment (
    id_equipment SERIAL PRIMARY KEY,
    name         VARCHAR(300) NOT NULL,
    type         VARCHAR(100) NOT NULL,
    status       VARCHAR(50) NOT NULL DEFAULT 'available'
                 CHECK (status IN ('available','in_use','maintenance')),
    ownership    VARCHAR(20) NOT NULL DEFAULT 'own'
                 CHECK (ownership IN ('own','rented')),
    cost         NUMERIC(12,2) NOT NULL DEFAULT 0.00 CHECK (cost >= 0),
    description  TEXT,
    id_venue     INTEGER NOT NULL REFERENCES venue(id_venue) ON DELETE RESTRICT,
    created_at   TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 7. RIDER_EQUIPMENT — Позиции райдера (связь райдер-оборудование)
-- ============================================================
CREATE TABLE rider_equipment (
    id_rider_equipment            SERIAL PRIMARY KEY,
    quantity      INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    is_provided   BOOLEAN NOT NULL DEFAULT FALSE,
    notes         TEXT,
    id_rider      INTEGER NOT NULL REFERENCES technical_rider(id_rider) ON DELETE CASCADE,
    id_equipment  INTEGER NOT NULL REFERENCES equipment(id_equipment) ON DELETE RESTRICT,
    UNIQUE (id_rider, id_equipment)
);

-- ============================================================
-- 8. TICKET — Билет
-- ============================================================
CREATE TABLE ticket (
    id_ticket  SERIAL PRIMARY KEY,
    category   VARCHAR(100) NOT NULL,
    price      NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    status     VARCHAR(20) NOT NULL DEFAULT 'free'
               CHECK (status IN ('free','sold','refunded')),
    buyer_name  VARCHAR(200),
    buyer_phone VARCHAR(30),
    sold_at     TIMESTAMP,
    id_event   INTEGER NOT NULL REFERENCES event(id_event) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 9. STAFF — Персонал
-- ============================================================
CREATE TABLE staff (
    id_staff   SERIAL PRIMARY KEY,
    full_name  VARCHAR(300) NOT NULL,
    role       VARCHAR(100) NOT NULL,
    phone      VARCHAR(30),
    email      VARCHAR(150),
    rate       NUMERIC(10,2) NOT NULL DEFAULT 0.00 CHECK (rate >= 0),
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 10. STAFF_ASSIGNMENT — Назначение персонала на мероприятие
-- ============================================================
CREATE TABLE staff_assignment (
    id_assignment  SERIAL PRIMARY KEY,
    role_at_event  VARCHAR(100) NOT NULL,
    rate           NUMERIC(10,2),
    id_event       INTEGER NOT NULL REFERENCES event(id_event) ON DELETE CASCADE,
    id_staff       INTEGER NOT NULL REFERENCES staff(id_staff) ON DELETE RESTRICT,
    created_at     TIMESTAMP DEFAULT NOW(),
    UNIQUE (id_event, id_staff)
);

-- ============================================================
-- 11. EXPENSE — Расходы по мероприятию
-- ============================================================
CREATE TABLE expense (
    id_expense   SERIAL PRIMARY KEY,
    category     VARCHAR(100) NOT NULL,
    amount       NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    description  TEXT,
    expense_date DATE NOT NULL DEFAULT CURRENT_DATE,
    id_event     INTEGER NOT NULL REFERENCES event(id_event) ON DELETE CASCADE,
    created_at   TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- ВТОРИЧНЫЕ ИНДЕКСЫ
-- ============================================================

-- Поиск мероприятий по дате (часто используется в фильтрах)
CREATE INDEX idx_event_date ON event(event_date);

-- Поиск мероприятий по статусу
CREATE INDEX idx_event_status ON event(status);

-- Поиск мероприятий по площадке
CREATE INDEX idx_event_venue ON event(id_venue);

-- Поиск бронирований по статусу
CREATE INDEX idx_booking_status ON booking(status);

-- Поиск бронирований по артисту
CREATE INDEX idx_booking_artist ON booking(id_artist);

-- Поиск билетов по мероприятию и статусу (для подсчёта продаж)
CREATE INDEX idx_ticket_event_status ON ticket(id_event, status);

-- Поиск расходов по дате
CREATE INDEX idx_expense_date ON expense(expense_date);

-- Поиск оборудования по площадке и типу
CREATE INDEX idx_equipment_venue_type ON equipment(id_venue, type);

-- ============================================================
-- ПОЛЬЗОВАТЕЛЬСКИЕ ПРЕДСТАВЛЕНИЯ (VIEW)
-- ============================================================

-- Представление 1: Финансовый итог по мероприятию
CREATE OR REPLACE VIEW v_event_financial_summary AS
SELECT
    e.id_event,
    e.title,
    e.event_date,
    e.status,
    v.name AS venue_name,
    COALESCE((SELECT SUM(t.price) FROM ticket t WHERE t.id_event = e.id_event AND t.status = 'sold'), 0) AS total_revenue,
    (
        COALESCE((SELECT SUM(ex.amount) FROM expense ex WHERE ex.id_event = e.id_event), 0)
        +
        COALESCE((
            SELECT SUM(re.quantity * eq.cost)
            FROM booking b
            JOIN technical_rider tr ON tr.id_booking = b.id_booking
            JOIN rider_equipment re ON re.id_rider = tr.id_rider
            JOIN equipment eq ON eq.id_equipment = re.id_equipment
            WHERE b.id_event = e.id_event AND eq.ownership = 'rented'
        ), 0)
    ) AS total_expenses,
    (
        COALESCE((SELECT SUM(t.price) FROM ticket t WHERE t.id_event = e.id_event AND t.status = 'sold'), 0)
        -
        (
            COALESCE((SELECT SUM(ex.amount) FROM expense ex WHERE ex.id_event = e.id_event), 0)
            +
            COALESCE((
                SELECT SUM(re.quantity * eq.cost)
                FROM booking b
                JOIN technical_rider tr ON tr.id_booking = b.id_booking
                JOIN rider_equipment re ON re.id_rider = tr.id_rider
                JOIN equipment eq ON eq.id_equipment = re.id_equipment
                WHERE b.id_event = e.id_event AND eq.ownership = 'rented'
            ), 0)
        )
    ) AS net_profit,
    COALESCE((SELECT COUNT(*) FROM ticket t WHERE t.id_event = e.id_event AND t.status = 'sold'), 0) AS tickets_sold,
    COALESCE((SELECT COUNT(*) FROM ticket t WHERE t.id_event = e.id_event), 0) AS tickets_total
FROM event e
JOIN venue v ON e.id_venue = v.id_venue;

-- Представление 2: Загруженность площадки по месяцам
CREATE OR REPLACE VIEW v_venue_load_monthly AS
SELECT
    v.id_venue,
    v.name AS venue_name,
    DATE_TRUNC('month', e.event_date) AS month,
    COUNT(e.id_event) AS events_count,
    COUNT(e.id_event) FILTER (WHERE e.status = 'completed') AS completed_count,
    ROUND(AVG(
        COUNT(t.id_ticket) FILTER (WHERE t.status = 'sold')::NUMERIC
        / NULLIF(v.capacity, 0) * 100
    ) OVER (PARTITION BY v.id_venue, DATE_TRUNC('month', e.event_date)), 1) AS avg_fill_pct
FROM venue v
JOIN event e ON e.id_venue = v.id_venue
LEFT JOIN ticket t ON t.id_event = e.id_event
GROUP BY v.id_venue, v.name, e.id_event, e.event_date, e.status, v.capacity;

-- Представление 3: Сводка по артистам
CREATE OR REPLACE VIEW v_artist_summary AS
SELECT
    a.id_artist,
    a.name AS artist_name,
    a.genre,
    COUNT(b.id_booking) AS total_bookings,
    COUNT(b.id_booking) FILTER (WHERE b.status = 'confirmed') AS confirmed_bookings,
    ROUND(AVG(b.fee), 2) AS avg_fee,
    MAX(e.event_date) AS last_performance
FROM artist a
LEFT JOIN booking b ON b.id_artist = a.id_artist
LEFT JOIN event e ON e.id_event = b.id_event
GROUP BY a.id_artist, a.name, a.genre;
