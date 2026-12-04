# Структура базы данных (PostgreSQL, 9 таблиц в 3НФ)

Схема базы данных описана в файле `db/init.sql` и спроектирована в третьей нормальной форме (3НФ) с поддержкой строгой ссылочной целостности.

## Перечень таблиц и связей
1. **room_categories** — категории номеров (`id`, `name`, `base_price`, `capacity`, `area_sqm`, `description`, `amenities`).
2. **rooms** — номерной фонд (`id`, `room_number`, `floor`, `category_id` FK -> `room_categories`, `status`, `notes`). Возможные статусы номера: `available`, `occupied`, `cleaning`, `maintenance`.
3. **guests** — картотека постояльцев / CRM (`id`, `full_name`, `passport_data` UNIQUE, `birth_date`, `citizenship`, `phone`, `email`, `loyalty_tier`, `notes`, `created_at`).
4. **staff** — сотрудники и учетные записи ИС (`id`, `full_name`, `role`, `username` UNIQUE, `password_hash`, `is_active`, `created_at`).
5. **bookings** — бронирования и проживания (`id`, `booking_code` UNIQUE, `guest_id` FK -> `guests`, `room_id` FK -> `rooms`, `created_by` FK -> `staff`, `check_in_date`, `check_out_date`, `actual_check_in`, `actual_check_out`, `guests_count`, `status`, `nightly_rate`, `discount_percent`, `notes`).
6. **services** — справочник дополнительных услуг (`id`, `name`, `category`, `price`, `unit`, `is_active`).
7. **booking_services** — оказанные услуги по конкретному проживанию (`id`, `booking_id` FK -> `bookings`, `service_id` FK -> `services`, `quantity`, `price_at_order`, `ordered_at`, `added_by`, `comment`).
8. **payments** — платежи и возвраты (`id`, `booking_id` FK -> `bookings`, `amount`, `payment_method`, `payment_type`, `receipt_number` UNIQUE, `paid_at`, `processed_by`, `notes`).
9. **housekeeping_tasks** — журнал уборки и технического обслуживания номеров (`id`, `room_id` FK -> `rooms`, `assigned_to` FK -> `staff`, `task_type`, `status`, `priority`, `created_at`, `completed_at`, `notes`).

## Защита от овербукинга (Exclusion Constraint)
На уровне СУБД PostgreSQL подключено расширение `btree_gist`. На таблицу `bookings` наложено ограничение `no_overlapping_active_bookings`:
`EXCLUDE USING gist (room_id WITH =, daterange(check_in_date, check_out_date, '[)') WITH &&) WHERE (status IN ('reserved', 'checked_in'))`.
Это гарантирует невозможность двойного бронирования одного номера даже при одновременных конкурентных запросах.