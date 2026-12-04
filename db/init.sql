-- Расширение btree_gist для запрета пересекающихся дат бронирования на уровне БД
CREATE EXTENSION IF NOT EXISTS btree_gist;

-- 1. Категории номеров
CREATE TABLE IF NOT EXISTS room_categories (
    id SERIAL PRIMARY KEY,
    name VARCHAR(80) NOT NULL UNIQUE,
    base_price NUMERIC(10, 2) NOT NULL CHECK (base_price > 0),
    capacity SMALLINT NOT NULL CHECK (capacity BETWEEN 1 AND 12),
    area_sqm NUMERIC(6, 2) NOT NULL CHECK (area_sqm > 0),
    description TEXT NOT NULL DEFAULT '',
    amenities TEXT NOT NULL DEFAULT ''
);

-- 2. Номерной фонд
CREATE TABLE IF NOT EXISTS rooms (
    id SERIAL PRIMARY KEY,
    room_number VARCHAR(20) NOT NULL UNIQUE,
    floor SMALLINT NOT NULL CHECK (floor BETWEEN -2 AND 100),
    category_id INTEGER NOT NULL REFERENCES room_categories(id) ON DELETE RESTRICT,
    status VARCHAR(20) NOT NULL DEFAULT 'available'
        CHECK (status IN ('available', 'occupied', 'cleaning', 'maintenance')),
    notes TEXT NOT NULL DEFAULT ''
);

-- 3. Гости (CRM постояльцев)
CREATE TABLE IF NOT EXISTS guests (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    passport_data VARCHAR(64) NOT NULL UNIQUE,
    birth_date DATE,
    citizenship VARCHAR(80) NOT NULL DEFAULT 'Россия',
    phone VARCHAR(32) NOT NULL,
    email VARCHAR(120) NOT NULL DEFAULT '',
    loyalty_tier VARCHAR(20) NOT NULL DEFAULT 'standard'
        CHECK (loyalty_tier IN ('standard', 'silver', 'gold', 'vip')),
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Персонал и учетные записи
CREATE TABLE IF NOT EXISTS staff (
    id SERIAL PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(20) NOT NULL
        CHECK (role IN ('admin', 'manager', 'reception', 'housekeeping')),
    username VARCHAR(60) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. Бронирования и проживания
CREATE TABLE IF NOT EXISTS bookings (
    id SERIAL PRIMARY KEY,
    booking_code VARCHAR(32) NOT NULL UNIQUE,
    guest_id INTEGER NOT NULL REFERENCES guests(id) ON DELETE RESTRICT,
    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
    created_by INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    check_in_date DATE NOT NULL,
    check_out_date DATE NOT NULL,
    actual_check_in TIMESTAMPTZ,
    actual_check_out TIMESTAMPTZ,
    guests_count SMALLINT NOT NULL DEFAULT 1 CHECK (guests_count >= 1),
    status VARCHAR(20) NOT NULL DEFAULT 'reserved'
        CHECK (status IN ('reserved', 'checked_in', 'checked_out', 'cancelled', 'no_show')),
    nightly_rate NUMERIC(10, 2) NOT NULL CHECK (nightly_rate > 0),
    discount_percent NUMERIC(5, 2) NOT NULL DEFAULT 0
        CHECK (discount_percent >= 0 AND discount_percent <= 100),
    notes TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT chk_booking_dates CHECK (check_out_date > check_in_date),
    CONSTRAINT no_overlapping_active_bookings
        EXCLUDE USING gist (
            room_id WITH =,
            daterange(check_in_date, check_out_date, '[)') WITH &&
        )
        WHERE (status IN ('reserved', 'checked_in'))
);

-- 6. Справочник дополнительных услуг
CREATE TABLE IF NOT EXISTS services (
    id SERIAL PRIMARY KEY,
    name VARCHAR(120) NOT NULL UNIQUE,
    category VARCHAR(20) NOT NULL
        CHECK (category IN ('food', 'spa', 'transfer', 'laundry', 'other')),
    price NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    unit VARCHAR(32) NOT NULL DEFAULT 'шт.',
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- 7. Оказанные услуги по проживанию
CREATE TABLE IF NOT EXISTS booking_services (
    id SERIAL PRIMARY KEY,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE RESTRICT,
    service_id INTEGER NOT NULL REFERENCES services(id) ON DELETE RESTRICT,
    quantity INTEGER NOT NULL DEFAULT 1 CHECK (quantity > 0),
    price_at_order NUMERIC(10, 2) NOT NULL CHECK (price_at_order >= 0),
    ordered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    added_by INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    comment TEXT NOT NULL DEFAULT ''
);

-- 8. Платежи и финансовые операции
CREATE TABLE IF NOT EXISTS payments (
    id SERIAL PRIMARY KEY,
    booking_id INTEGER NOT NULL REFERENCES bookings(id) ON DELETE RESTRICT,
    amount NUMERIC(10, 2) NOT NULL CHECK (amount > 0),
    payment_method VARCHAR(20) NOT NULL
        CHECK (payment_method IN ('cash', 'card', 'transfer', 'corporate')),
    payment_type VARCHAR(20) NOT NULL
        CHECK (payment_type IN ('prepayment', 'final', 'refund')),
    receipt_number VARCHAR(40) NOT NULL UNIQUE,
    paid_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    processed_by INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    notes TEXT NOT NULL DEFAULT ''
);

-- 9. Журнал уборки и обслуживания номеров (Хаускипинг)
CREATE TABLE IF NOT EXISTS housekeeping_tasks (
    id SERIAL PRIMARY KEY,
    room_id INTEGER NOT NULL REFERENCES rooms(id) ON DELETE RESTRICT,
    assigned_to INTEGER REFERENCES staff(id) ON DELETE SET NULL,
    task_type VARCHAR(30) NOT NULL
        CHECK (task_type IN ('checkout_cleaning', 'daily_cleaning', 'maintenance')),
    status VARCHAR(20) NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'in_progress', 'done')),
    priority VARCHAR(15) NOT NULL DEFAULT 'normal'
        CHECK (priority IN ('normal', 'urgent')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    notes TEXT NOT NULL DEFAULT ''
);

-- Индексы для ускорения поиска и аналитики
CREATE INDEX IF NOT EXISTS idx_bookings_dates ON bookings (check_in_date, check_out_date);
CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings (status);
CREATE INDEX IF NOT EXISTS idx_bookings_guest ON bookings (guest_id);
CREATE INDEX IF NOT EXISTS idx_guests_full_name ON guests (full_name);
CREATE INDEX IF NOT EXISTS idx_payments_booking ON payments (booking_id);
CREATE INDEX IF NOT EXISTS idx_booking_services_booking ON booking_services (booking_id);
CREATE INDEX IF NOT EXISTS idx_housekeeping_status ON housekeeping_tasks (status);

-- ==========================================================
-- Демонстрационное наполнение (Seed Data)
-- ==========================================================

INSERT INTO staff (full_name, role, username, password_hash) VALUES
    ('Соколов Артем Викторович', 'admin', 'admin', 'INIT:admin123'),
    ('Волкова Елена Сергеевна', 'manager', 'manager', 'INIT:manager123'),
    ('Кузнецова Анна Игоревна', 'reception', 'reception', 'INIT:recep123'),
    ('Петрова Мария Дмитриевна', 'housekeeping', 'maid', 'INIT:maid123')
ON CONFLICT (username) DO NOTHING;

INSERT INTO room_categories (name, base_price, capacity, area_sqm, description, amenities) VALUES
    ('Стандарт', 4200.00, 2, 22.0, 'Уютный номер с двуспальной кроватью и рабочей зоной.', 'Wi-Fi, Кондиционер, ТВ, Фен, Сейф'),
    ('Комфорт', 5900.00, 2, 28.0, 'Просторный номер с панорамным окном и кофемашиной.', 'Wi-Fi, Кондиционер, Smart-ТВ, Кофемашина, Халаты'),
    ('Семейный', 7800.00, 4, 40.0, 'Двухкомнатный номер для комфортного размещения семьи.', 'Wi-Fi, 2 ТВ, Кухонный уголок, Диван-кровать, Балкон'),
    ('Люкс', 11500.00, 3, 52.0, 'Элегантный люкс с гостиной зоной и ванной-джакузи.', 'Wi-Fi, Джакузи, Мини-бар, Панорамный вид, Рабочий кабинет'),
    ('Президентский', 22000.00, 4, 95.0, 'Флагманские апартаменты на верхнем этаже отеля.', 'Wi-Fi, Терраса, Сауна, Персональный консьерж, Трансфер')
ON CONFLICT (name) DO NOTHING;

INSERT INTO rooms (room_number, floor, category_id, status, notes) VALUES
    ('101', 1, 1, 'occupied', 'Тихий двор'),
    ('102', 1, 1, 'occupied', 'Рядом с лифтом'),
    ('103', 1, 1, 'available', 'Две раздельные кровати'),
    ('104', 1, 2, 'available', 'Вид на сквер'),
    ('201', 2, 2, 'occupied', 'Повышенная звукоизоляция'),
    ('202', 2, 2, 'cleaning', 'Требуется замена постельного белья'),
    ('203', 2, 3, 'available', 'Детская кроватка по запросу'),
    ('204', 2, 3, 'available', 'Угловой светлый номер'),
    ('301', 3, 4, 'occupied', 'Вид на набережную'),
    ('302', 3, 4, 'maintenance', 'Плановая профилактика кондиционера'),
    ('303', 3, 2, 'available', 'Балкон с креслами'),
    ('401', 4, 5, 'available', 'Панорамная терраса на город')
ON CONFLICT (room_number) DO NOTHING;

INSERT INTO guests (full_name, passport_data, birth_date, citizenship, phone, email, loyalty_tier, notes) VALUES
    ('Иванов Дмитрий Алексеевич', '4510 782341', '1988-04-15', 'Россия', '+7 (916) 445-12-09', 'd.ivanov@example.ru', 'gold', 'Предпочитает высокий этаж'),
    ('Смирнова Ольга Павловна', '4012 918273', '1992-09-23', 'Россия', '+7 (921) 778-34-11', 'smirnova.o@example.ru', 'silver', 'Вегетарианский завтрак'),
    ('Морозов Кирилл Владимирович', '4609 334128', '1980-11-05', 'Россия', '+7 (903) 551-90-44', 'k.morozov@example.ru', 'vip', 'VIP-гость, ранний заезд по возможности'),
    ('Ахметов Тимур Маратович', 'N10293847', '1990-02-19', 'Казахстан', '+7 (701) 312-45-67', 't.akhmetov@example.kz', 'standard', 'Командировка, закрывающие документы'),
    ('Белова Екатерина Андреевна', '4515 662190', '1995-07-30', 'Россия', '+7 (926) 890-11-22', 'k.belova@example.ru', 'silver', 'Без перьевых подушек'),
    ('Новиков Сергей Николаевич', '4508 119044', '1975-12-12', 'Россия', '+7 (985) 204-77-88', 'novikov.sn@example.ru', 'standard', 'Парковочное место'),
    ('Орлова Наталья Васильевна', '4018 553901', '1986-06-08', 'Россия', '+7 (911) 632-09-55', 'orlova.nv@example.ru', 'gold', 'Любит номер с балконом')
ON CONFLICT (passport_data) DO NOTHING;

INSERT INTO services (name, category, price, unit, is_active) VALUES
    ('Завтрак «Шведский стол»', 'food', 950.00, 'персона/день', TRUE),
    ('Трансфер из аэропорта', 'transfer', 2500.00, 'поездка', TRUE),
    ('SPA-комплекс и сауна (2 часа)', 'spa', 3200.00, 'посещение', TRUE),
    ('Экспресс-прачечная и глажка', 'laundry', 800.00, 'комплект', TRUE),
    ('Мини-бар: набор напитков и снеков', 'food', 1450.00, 'набор', TRUE),
    ('Охраняемый подземный паркинг', 'other', 700.00, 'сутки', TRUE)
ON CONFLICT (name) DO NOTHING;

-- Бронирования с привязкой к CURRENT_DATE, чтобы интерфейс всегда отображал живые данные
INSERT INTO bookings (
    booking_code, guest_id, room_id, created_by,
    check_in_date, check_out_date, actual_check_in, actual_check_out,
    guests_count, status, nightly_rate, discount_percent, notes
) VALUES
    ('HF-2026-0001', 1, 1, 3, CURRENT_DATE - 2, CURRENT_DATE + 2, NOW() - INTERVAL '2 days', NULL, 1, 'checked_in', 4200.00, 10.00, 'Проживает, оплачена предоплата'),
    ('HF-2026-0002', 2, 2, 3, CURRENT_DATE - 3, CURRENT_DATE, NOW() - INTERVAL '3 days', NULL, 2, 'checked_in', 4200.00, 5.00, 'Выезд сегодня до 12:00'),
    ('HF-2026-0003', 3, 9, 2, CURRENT_DATE - 1, CURRENT_DATE, NOW() - INTERVAL '1 day', NULL, 2, 'checked_in', 11500.00, 15.00, 'VIP выезд сегодня'),
    ('HF-2026-0004', 4, 3, 3, CURRENT_DATE, CURRENT_DATE + 4, NULL, NULL, 1, 'reserved', 4200.00, 0.00, 'Заезд сегодня после 14:00, корпоративный'),
    ('HF-2026-0005', 5, 7, 3, CURRENT_DATE, CURRENT_DATE + 2, NULL, NULL, 3, 'reserved', 7800.00, 5.00, 'Заезд семьи сегодня вечером'),
    ('HF-2026-0006', 6, 5, 3, CURRENT_DATE - 1, CURRENT_DATE + 3, NOW() - INTERVAL '1 day', NULL, 1, 'checked_in', 5900.00, 0.00, 'Командировка'),
    ('HF-2026-0007', 7, 8, 2, CURRENT_DATE + 1, CURRENT_DATE + 5, NULL, NULL, 2, 'reserved', 7800.00, 10.00, 'Раннее бронирование'),
    ('HF-2026-0008', 3, 12, 1, CURRENT_DATE + 2, CURRENT_DATE + 7, NULL, NULL, 2, 'reserved', 22000.00, 15.00, 'Президентский люкс, требуется трансфер'),
    ('HF-2026-0009', 1, 6, 3, CURRENT_DATE - 4, CURRENT_DATE - 1, NOW() - INTERVAL '4 days', NOW() - INTERVAL '1 day', 1, 'checked_out', 5900.00, 10.00, 'Успешно завершено'),
    ('HF-2026-0010', 2, 11, 3, CURRENT_DATE - 7, CURRENT_DATE - 4, NOW() - INTERVAL '7 days', NOW() - INTERVAL '4 days', 2, 'checked_out', 5900.00, 5.00, 'Прошлый визит'),
    ('HF-2026-0011', 4, 4, 3, CURRENT_DATE + 3, CURRENT_DATE + 6, NULL, NULL, 1, 'reserved', 5900.00, 0.00, 'Повторный приезд'),
    ('HF-2026-0012', 5, 1, 3, CURRENT_DATE + 4, CURRENT_DATE + 8, NULL, NULL, 2, 'reserved', 4200.00, 5.00, 'Бронь на следующую неделю')
ON CONFLICT (booking_code) DO NOTHING;

INSERT INTO booking_services (booking_id, service_id, quantity, price_at_order, ordered_at, added_by, comment) VALUES
    (1, 1, 2, 950.00, NOW() - INTERVAL '1 day', 3, 'Завтрак на 2 дня'),
    (1, 4, 1, 800.00, NOW() - INTERVAL '1 day', 3, 'Глажка костюма'),
    (2, 1, 4, 950.00, NOW() - INTERVAL '2 days', 3, 'Завтраки на двоих'),
    (3, 2, 1, 2500.00, NOW() - INTERVAL '1 day', 2, 'Встреча в Шереметьево'),
    (3, 3, 1, 3200.00, NOW() - INTERVAL '12 hours', 3, 'Вечерний SPA'),
    (6, 6, 3, 700.00, NOW() - INTERVAL '1 day', 3, 'Паркинг место #14'),
    (9, 1, 3, 950.00, NOW() - INTERVAL '3 days', 3, 'Завтраки'),
    (10, 5, 1, 1450.00, NOW() - INTERVAL '5 days', 3, 'Мини-бар')
ON CONFLICT DO NOTHING;

INSERT INTO payments (booking_id, amount, payment_method, payment_type, receipt_number, paid_at, processed_by, notes) VALUES
    (1, 8000.00, 'card', 'prepayment', 'RCP-2026-0001', NOW() - INTERVAL '2 days', 3, 'Предоплата при заселении'),
    (2, 15770.00, 'card', 'final', 'RCP-2026-0002', NOW() - INTERVAL '3 days', 3, 'Полная оплата за 3 ночи и завтраки'),
    (3, 10000.00, 'card', 'prepayment', 'RCP-2026-0003', NOW() - INTERVAL '1 day', 2, 'Депозит при заселении'),
    (4, 16800.00, 'corporate', 'prepayment', 'RCP-2026-0004', NOW() - INTERVAL '1 day', 3, 'Оплата по счету от организации'),
    (6, 12000.00, 'cash', 'prepayment', 'RCP-2026-0005', NOW() - INTERVAL '1 day', 3, 'Наличный аванс'),
    (9, 18780.00, 'card', 'final', 'RCP-2026-0006', NOW() - INTERVAL '1 day', 3, 'Итоговый расчет при выезде'),
    (10, 18265.00, 'transfer', 'final', 'RCP-2026-0007', NOW() - INTERVAL '4 days', 3, 'Перевод по СБП')
ON CONFLICT (receipt_number) DO NOTHING;

INSERT INTO housekeeping_tasks (room_id, assigned_to, task_type, status, priority, notes) VALUES
    (6, 4, 'checkout_cleaning', 'pending', 'urgent', 'Генеральная уборка после выезда гостя'),
    (10, 4, 'maintenance', 'in_progress', 'normal', 'Проверка дренажа сплит-системы'),
    (1, 4, 'daily_cleaning', 'done', 'normal', 'Ежедневная уборка выполнена')
ON CONFLICT DO NOTHING;