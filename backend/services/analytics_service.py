import csv
import io
from typing import Any

from backend.core.exceptions import ValidationError
from backend.repositories.analytics_repo import AnalyticsRepository


class AnalyticsService:
    """Расчет отельных KPI (Occupancy, ADR, RevPAR) и формирование CSV-отчетов."""

    def __init__(self, analytics_repo: AnalyticsRepository) -> None:
        self._repo = analytics_repo

    def get_dashboard_summary(self) -> dict[str, Any]:
        counts = self._repo.get_room_status_counts()
        arrivals = self._repo.get_today_arrivals()
        departures = self._repo.get_today_departures()
        cat_occ_raw = self._repo.get_category_occupancy()
        fin = self._repo.get_financial_kpis()
        daily_rev = self._repo.get_daily_revenue_7d()

        total_rooms = max(counts["total_rooms"], 1)
        occupancy_rate = round((counts["occupied_rooms"] / total_rooms) * 100, 1)
        adr = round(float(fin.get("adr", 0.0)), 2)
        revpar = round(adr * (counts["occupied_rooms"] / total_rooms), 2)

        room_rev = round(float(fin.get("total_room_revenue", 0.0)), 2)
        svc_rev = round(float(fin.get("total_services_revenue", 0.0)), 2)
        total_paid = round(float(fin.get("total_paid_all", 0.0)), 2)
        pending_balance = round(max((room_rev + svc_rev) - total_paid, 0.0), 2)

        category_occupancy = []
        for row in cat_occ_raw:
            t = row["total_rooms"]
            o = row["occupied_rooms"]
            category_occupancy.append(
                {
                    "category_name": row["category_name"],
                    "total_rooms": t,
                    "occupied_rooms": o,
                    "occupancy_pct": round((o / t) * 100, 1) if t > 0 else 0.0,
                }
            )

        return {
            "kpi": {
                **counts,
                "occupancy_rate": occupancy_rate,
                "arrivals_today": len(arrivals),
                "departures_today": len(departures),
                "month_revenue": round(float(fin.get("month_revenue", 0.0)), 2),
                "adr": adr,
                "revpar": revpar,
            },
            "arrivals": arrivals,
            "departures": departures,
            "category_occupancy": category_occupancy,
            "revenue_breakdown": {
                "room_revenue": room_rev,
                "services_revenue": svc_rev,
                "total_paid": total_paid,
                "pending_balance": pending_balance,
            },
            "daily_revenue": [
                {"date": row["day"].isoformat(), "amount": round(float(row["amount"]), 2)}
                for row in daily_rev
            ],
        }

    def export_csv(self, dataset: str) -> tuple[str, bytes]:
        if dataset == "guests":
            rows = self._repo.export_guests_rows()
            headers = ["ID", "ФИО", "Паспорт", "Дата рождения", "Гражданство", "Телефон", "Email", "Лояльность", "Заметки"]
            keys = ["id", "full_name", "passport_data", "birth_date", "citizenship", "phone", "email", "loyalty_tier", "notes"]
        elif dataset == "bookings":
            rows = self._repo.export_bookings_rows()
            headers = ["Код брони", "Гость", "Номер", "Категория", "Заезд", "Выезд", "Гостей", "Статус", "Тариф (руб)", "Скидка (%)"]
            keys = ["booking_code", "guest_name", "room_number", "category_name", "check_in_date", "check_out_date", "guests_count", "status", "nightly_rate", "discount_percent"]
        elif dataset == "payments":
            rows = self._repo.export_payments_rows()
            headers = ["Чек", "Код брони", "Гость", "Сумма (руб)", "Способ", "Тип", "Дата", "Примечание"]
            keys = ["receipt_number", "booking_code", "guest_name", "amount", "payment_method", "payment_type", "paid_at", "notes"]
        else:
            raise ValidationError("Неизвестный набор данных для экспорта. Доступно: guests, bookings, payments.")

        buf = io.StringIO()
        writer = csv.writer(buf, delimiter=";")
        writer.writerow(headers)
        for row in rows:
            writer.writerow(["" if row.get(k) is None else str(row.get(k)) for k in keys])

        return f"hotelflow_{dataset}.csv", buf.getvalue().encode("utf-8-sig")