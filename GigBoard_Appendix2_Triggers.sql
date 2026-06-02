-- ============================================================
-- GigBoard — Триггеры и хранимые процедуры
-- СУБД: PostgreSQL 15+  (PL/pgSQL)
-- ============================================================

-- ============================================================
-- ХРАНИМАЯ ПРОЦЕДУРА 1: Продажа билета
-- Атомарно продаёт билет: проверяет статус, обновляет запись
-- ============================================================
CREATE OR REPLACE PROCEDURE sp_sell_ticket(
    p_id_ticket   INTEGER,
    p_buyer_name  VARCHAR,
    p_buyer_phone VARCHAR
)
LANGUAGE plpgsql AS $$
DECLARE
    v_status   VARCHAR(20);
    v_id_event INTEGER;
    v_capacity INTEGER;
    v_sold     INTEGER;
BEGIN
    -- Получить статус и мероприятие
    SELECT status, id_event INTO v_status, v_id_event
    FROM ticket WHERE id_ticket = p_id_ticket FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Билет с id=% не найден', p_id_ticket;
    END IF;

    IF v_status <> 'free' THEN
        RAISE EXCEPTION 'Билет с id=% недоступен для продажи (статус: %)',
            p_id_ticket, v_status;
    END IF;

    -- Проверить вместимость площадки
    SELECT v.capacity INTO v_capacity
    FROM event e JOIN venue v ON e.id_venue = v.id_venue
    WHERE e.id_event = v_id_event;

    SELECT COUNT(*) INTO v_sold
    FROM ticket WHERE id_event = v_id_event AND status = 'sold';

    IF v_sold >= v_capacity THEN
        RAISE EXCEPTION 'Вместимость площадки исчерпана (% мест)', v_capacity;
    END IF;

    -- Продать билет
    UPDATE ticket
    SET status      = 'sold',
        buyer_name  = p_buyer_name,
        buyer_phone = p_buyer_phone,
        sold_at     = NOW()
    WHERE id_ticket = p_id_ticket;

    RAISE NOTICE 'Билет % успешно продан покупателю %', p_id_ticket, p_buyer_name;
END;
$$;

-- ============================================================
-- ХРАНИМАЯ ПРОЦЕДУРА 2: Подтверждение бронирования артиста
-- Меняет статус бронирования и связанного мероприятия
-- ============================================================
CREATE OR REPLACE PROCEDURE sp_confirm_booking(
    p_id_booking INTEGER
)
LANGUAGE plpgsql AS $$
DECLARE
    v_status   VARCHAR(50);
    v_id_event INTEGER;
BEGIN
    SELECT status, id_event INTO v_status, v_id_event
    FROM booking WHERE id_booking = p_id_booking FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Бронирование с id=% не найдено', p_id_booking;
    END IF;

    IF v_status = 'confirmed' THEN
        RAISE NOTICE 'Бронирование % уже подтверждено', p_id_booking;
        RETURN;
    END IF;

    IF v_status = 'cancelled' THEN
        RAISE EXCEPTION 'Невозможно подтвердить отменённое бронирование (id=%)', p_id_booking;
    END IF;

    UPDATE booking
    SET status = 'confirmed'
    WHERE id_booking = p_id_booking;

    -- Если мероприятие в статусе 'planned' → переводим в 'confirmed'
    UPDATE event
    SET status     = 'confirmed',
        updated_at = NOW()
    WHERE id_event = v_id_event AND status = 'planned';

    RAISE NOTICE 'Бронирование % подтверждено', p_id_booking;
END;
$$;

-- ============================================================
-- ХРАНИМАЯ ПРОЦЕДУРА 3: Закрытие мероприятия
-- Переводит мероприятие в статус 'completed', возвращает итоги
-- ============================================================
CREATE OR REPLACE PROCEDURE sp_complete_event(
    p_id_event INTEGER,
    OUT p_revenue  NUMERIC,
    OUT p_expenses NUMERIC,
    OUT p_profit   NUMERIC
)
LANGUAGE plpgsql AS $$
DECLARE
    v_status VARCHAR(50);
    v_equipment_rent NUMERIC;
BEGIN
    SELECT status INTO v_status
    FROM event WHERE id_event = p_id_event FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'Мероприятие с id=% не найдено', p_id_event;
    END IF;

    IF v_status NOT IN ('confirmed', 'planned') THEN
        RAISE EXCEPTION 'Нельзя закрыть мероприятие в статусе "%"', v_status;
    END IF;

    UPDATE event
    SET status = 'completed', updated_at = NOW()
    WHERE id_event = p_id_event;

    SELECT
        COALESCE(SUM(price) FILTER (WHERE status = 'sold'), 0)
    INTO p_revenue
    FROM ticket WHERE id_event = p_id_event;

    SELECT COALESCE(SUM(amount), 0)
    INTO p_expenses
    FROM expense WHERE id_event = p_id_event;

    SELECT COALESCE(SUM(re.quantity * eq.cost), 0)
    INTO v_equipment_rent
    FROM booking b
    JOIN technical_rider tr ON tr.id_booking = b.id_booking
    JOIN rider_equipment re ON re.id_rider = tr.id_rider
    JOIN equipment eq ON eq.id_equipment = re.id_equipment
    WHERE b.id_event = p_id_event AND eq.ownership = 'rented';

    p_expenses := p_expenses + v_equipment_rent;
    p_profit := p_revenue - p_expenses;

    RAISE NOTICE 'Мероприятие % закрыто. Выручка: %, Расходы: %, Прибыль: %',
        p_id_event, p_revenue, p_expenses, p_profit;
END;
$$;

-- ============================================================
-- ТРИГГЕР 1: Автообновление updated_at у event
-- ============================================================
CREATE OR REPLACE FUNCTION trg_event_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER trg_event_updated_at
BEFORE UPDATE ON event
FOR EACH ROW EXECUTE FUNCTION trg_event_updated_at();

-- ============================================================
-- ТРИГГЕР 2: Автообновление updated_at у technical_rider
-- ============================================================
CREATE OR REPLACE FUNCTION trg_rider_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER trg_rider_updated_at
BEFORE UPDATE ON technical_rider
FOR EACH ROW EXECUTE FUNCTION trg_rider_updated_at();

-- ============================================================
-- ТРИГГЕР 3: Запрет продажи билетов на отменённое мероприятие
-- ============================================================
CREATE OR REPLACE FUNCTION trg_check_event_status_on_ticket()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
DECLARE
    v_status VARCHAR(50);
BEGIN
    SELECT status INTO v_status FROM event WHERE id_event = NEW.id_event;

    IF v_status = 'cancelled' THEN
        RAISE EXCEPTION
            'Нельзя продать билет на отменённое мероприятие (id_event=%)', NEW.id_event;
    END IF;

    IF v_status = 'completed' THEN
        RAISE EXCEPTION
            'Нельзя продать билет на завершённое мероприятие (id_event=%)', NEW.id_event;
    END IF;

    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER trg_check_event_status_on_ticket
BEFORE INSERT OR UPDATE ON ticket
FOR EACH ROW EXECUTE FUNCTION trg_check_event_status_on_ticket();

-- ============================================================
-- ТРИГГЕР 4: Автоматически снять статус sold при возврате билета
-- ============================================================
CREATE OR REPLACE FUNCTION trg_ticket_refund()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.status = 'refunded' AND OLD.status = 'sold' THEN
        NEW.buyer_name  := NULL;
        NEW.buyer_phone := NULL;
        NEW.sold_at     := NULL;
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER trg_ticket_refund
BEFORE UPDATE ON ticket
FOR EACH ROW EXECUTE FUNCTION trg_ticket_refund();
