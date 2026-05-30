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
    venue_id    SERIAL PRIMARY KEY,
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
    artist_id     SERIAL PRIMARY KEY,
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
    event_id   SERIAL PRIMARY KEY,
    title      VARCHAR(300) NOT NULL,
    event_date TIMESTAMP NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    status     VARCHAR(50) NOT NULL DEFAULT 'draft'
               CHECK (status IN ('draft','planned','confirmed','completed','cancelled')),
    budget     NUMERIC(12,2),
    description TEXT,
    venue_id   INTEGER NOT NULL REFERENCES venue(venue_id) ON DELETE RESTRICT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 4. BOOKING — Бронирование артиста
-- ============================================================
CREATE TABLE booking (
    booking_id   SERIAL PRIMARY KEY,
    fee          NUMERIC(12,2),
    status       VARCHAR(50) NOT NULL DEFAULT 'negotiation'
                 CHECK (status IN ('negotiation','confirmed','cancelled')),
    booking_date DATE NOT NULL DEFAULT CURRENT_DATE,
    notes        TEXT,
    event_id     INTEGER NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
    artist_id    INTEGER NOT NULL REFERENCES artist(artist_id) ON DELETE RESTRICT,
    created_at   TIMESTAMP DEFAULT NOW(),
    UNIQUE (event_id, artist_id)
);

-- ============================================================
-- 5. TECHNICAL_RIDER — Технический райдер
-- ============================================================
CREATE TABLE technical_rider (
    rider_id     SERIAL PRIMARY KEY,
    requirements TEXT NOT NULL,
    created_at   TIMESTAMP DEFAULT NOW(),
    updated_at   TIMESTAMP DEFAULT NOW(),
    booking_id   INTEGER NOT NULL UNIQUE REFERENCES booking(booking_id) ON DELETE CASCADE
);

-- ============================================================
-- 6. EQUIPMENT — Оборудование площадки
-- ============================================================
CREATE TABLE equipment (
    equipment_id SERIAL PRIMARY KEY,
    name         VARCHAR(300) NOT NULL,
    type         VARCHAR(100) NOT NULL,
    status       VARCHAR(50) NOT NULL DEFAULT 'available'
                 CHECK (status IN ('available','in_use','maintenance')),
    ownership    VARCHAR(20) NOT NULL DEFAULT 'own'
                 CHECK (ownership IN ('own','rented')),
    cost         NUMERIC(12,2) NOT NULL DEFAULT 0.00 CHECK (cost >= 0),
    description  TEXT,
    venue_id     INTEGER NOT NULL REFERENCES venue(venue_id) ON DELETE RESTRICT,
    created_at   TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 7. RIDER_EQUIPMENT — Позиции райдера (связь райдер-оборудование)
-- ============================================================
CREATE TABLE rider_equipment (
    id            SERIAL PRIMARY KEY,
    quantity      INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    is_provided   BOOLEAN NOT NULL DEFAULT FALSE,
    notes         TEXT,
    rider_id      INTEGER NOT NULL REFERENCES technical_rider(rider_id) ON DELETE CASCADE,
    equipment_id  INTEGER NOT NULL REFERENCES equipment(equipment_id) ON DELETE RESTRICT,
    UNIQUE (rider_id, equipment_id)
);

-- ============================================================
-- 8. TICKET — Билет
-- ============================================================
CREATE TABLE ticket (
    ticket_id  SERIAL PRIMARY KEY,
    category   VARCHAR(100) NOT NULL,
    price      NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    status     VARCHAR(20) NOT NULL DEFAULT 'free'
               CHECK (status IN ('free','sold','refunded')),
    buyer_name  VARCHAR(200),
    buyer_phone VARCHAR(30),
    sold_at     TIMESTAMP,
    event_id   INTEGER NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
    created_at TIMESTAMP DEFAULT NOW()
);

-- ============================================================
-- 9. STAFF — Персонал
-- ============================================================
CREATE TABLE staff (
    staff_id   SERIAL PRIMARY KEY,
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
    assignment_id  SERIAL PRIMARY KEY,
    role_at_event  VARCHAR(100) NOT NULL,
    rate           NUMERIC(10,2),
    event_id       INTEGER NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
    staff_id       INTEGER NOT NULL REFERENCES staff(staff_id) ON DELETE RESTRICT,
    created_at     TIMESTAMP DEFAULT NOW(),
    UNIQUE (event_id, staff_id)
);

-- ============================================================
-- 11. EXPENSE — Расходы по мероприятию
-- ============================================================
CREATE TABLE expense (
    expense_id   SERIAL PRIMARY KEY,
    category     VARCHAR(100) NOT NULL,
    amount       NUMERIC(12,2) NOT NULL CHECK (amount > 0),
    description  TEXT,
    expense_date DATE NOT NULL DEFAULT CURRENT_DATE,
    event_id     INTEGER NOT NULL REFERENCES event(event_id) ON DELETE CASCADE,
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
CREATE INDEX idx_event_venue ON event(venue_id);

-- Поиск бронирований по статусу
CREATE INDEX idx_booking_status ON booking(status);

-- Поиск бронирований по артисту
CREATE INDEX idx_booking_artist ON booking(artist_id);

-- Поиск билетов по мероприятию и статусу (для подсчёта продаж)
CREATE INDEX idx_ticket_event_status ON ticket(event_id, status);

-- Поиск расходов по дате
CREATE INDEX idx_expense_date ON expense(expense_date);

-- Поиск оборудования по площадке и типу
CREATE INDEX idx_equipment_venue_type ON equipment(venue_id, type);

-- ============================================================
-- ПОЛЬЗОВАТЕЛЬСКИЕ ПРЕДСТАВЛЕНИЯ (VIEW)
-- ============================================================

-- Представление 1: Финансовый итог по мероприятию
CREATE OR REPLACE VIEW v_event_financial_summary AS
SELECT
    e.event_id,
    e.title,
    e.event_date,
    e.status,
    v.name AS venue_name,
    COALESCE((SELECT SUM(t.price) FROM ticket t WHERE t.event_id = e.event_id AND t.status = 'sold'), 0) AS total_revenue,
    (
        COALESCE((SELECT SUM(ex.amount) FROM expense ex WHERE ex.event_id = e.event_id), 0)
        +
        COALESCE((
            SELECT SUM(re.quantity * eq.cost)
            FROM booking b
            JOIN technical_rider tr ON tr.booking_id = b.booking_id
            JOIN rider_equipment re ON re.rider_id = tr.rider_id
            JOIN equipment eq ON eq.equipment_id = re.equipment_id
            WHERE b.event_id = e.event_id AND eq.ownership = 'rented'
        ), 0)
    ) AS total_expenses,
    (
        COALESCE((SELECT SUM(t.price) FROM ticket t WHERE t.event_id = e.event_id AND t.status = 'sold'), 0)
        -
        (
            COALESCE((SELECT SUM(ex.amount) FROM expense ex WHERE ex.event_id = e.event_id), 0)
            +
            COALESCE((
                SELECT SUM(re.quantity * eq.cost)
                FROM booking b
                JOIN technical_rider tr ON tr.booking_id = b.booking_id
                JOIN rider_equipment re ON re.rider_id = tr.rider_id
                JOIN equipment eq ON eq.equipment_id = re.equipment_id
                WHERE b.event_id = e.event_id AND eq.ownership = 'rented'
            ), 0)
        )
    ) AS net_profit,
    COALESCE((SELECT COUNT(*) FROM ticket t WHERE t.event_id = e.event_id AND t.status = 'sold'), 0) AS tickets_sold,
    COALESCE((SELECT COUNT(*) FROM ticket t WHERE t.event_id = e.event_id), 0) AS tickets_total
FROM event e
JOIN venue v ON e.venue_id = v.venue_id;

-- Представление 2: Загруженность площадки по месяцам
CREATE OR REPLACE VIEW v_venue_load_monthly AS
SELECT
    v.venue_id,
    v.name AS venue_name,
    DATE_TRUNC('month', e.event_date) AS month,
    COUNT(e.event_id) AS events_count,
    COUNT(e.event_id) FILTER (WHERE e.status = 'completed') AS completed_count,
    ROUND(AVG(
        COUNT(t.ticket_id) FILTER (WHERE t.status = 'sold')::NUMERIC
        / NULLIF(v.capacity, 0) * 100
    ) OVER (PARTITION BY v.venue_id, DATE_TRUNC('month', e.event_date)), 1) AS avg_fill_pct
FROM venue v
JOIN event e ON e.venue_id = v.venue_id
LEFT JOIN ticket t ON t.event_id = e.event_id
GROUP BY v.venue_id, v.name, e.event_id, e.event_date, e.status, v.capacity;

-- Представление 3: Сводка по артистам
CREATE OR REPLACE VIEW v_artist_summary AS
SELECT
    a.artist_id,
    a.name AS artist_name,
    a.genre,
    COUNT(b.booking_id) AS total_bookings,
    COUNT(b.booking_id) FILTER (WHERE b.status = 'confirmed') AS confirmed_bookings,
    ROUND(AVG(b.fee), 2) AS avg_fee,
    MAX(e.event_date) AS last_performance
FROM artist a
LEFT JOIN booking b ON b.artist_id = a.artist_id
LEFT JOIN event e ON e.event_id = b.event_id
GROUP BY a.artist_id, a.name, a.genre;
