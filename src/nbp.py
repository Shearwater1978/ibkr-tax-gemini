# src/nbp.py

import requests
import calendar
from datetime import datetime, timedelta, date
from decimal import Decimal
from typing import Any, Dict, Optional
from src.diagnostics import CalculationDiagnostic, NBPRateError

# Глобальный кэш: {(currency, year, month): {date_str: rate_decimal}}
_MONTHLY_CACHE: Dict[tuple, Dict[str, Decimal]] = {}
# Months fetched from NBP in this process and not yet handed to storage.
_FETCHED_MONTHS: set = set()


def month_is_final(year: int, month: int, today: Optional[date] = None) -> bool:
    """A month's rates are final once the month has ended."""
    today = today or date.today()
    return date(year, month, calendar.monthrange(year, month)[1]) < today


def seed_month_cache(months: Dict[tuple, Dict[str, Any]]) -> None:
    """Load stored months; months already in memory are kept."""
    for key, rates in months.items():
        if key not in _MONTHLY_CACHE:
            _MONTHLY_CACHE[key] = {day: Decimal(str(r)) for day, r in rates.items()}


def take_final_fetched_months() -> Dict[tuple, Dict[str, Decimal]]:
    """Return months fetched from NBP that are final, and forget them."""
    final = {}
    for key in list(_FETCHED_MONTHS):
        _, year, month = key
        if month_is_final(year, month):
            final[key] = dict(_MONTHLY_CACHE.get(key, {}))
            _FETCHED_MONTHS.discard(key)
    return final


def fetch_month_rates(currency: str, year: int, month: int) -> None:
    """
    Загружает курсы валют за ВЕСЬ месяц одним запросом и сохраняет в глобальный кэш.
    """
    cache_key = (currency, year, month)
    if cache_key in _MONTHLY_CACHE:
        return  # Уже загружено

    # Вычисляем первый и последний день месяца
    start_date = date(year, month, 1)
    last_day = calendar.monthrange(year, month)[1]
    end_date = date(year, month, last_day)

    # Если запрашиваем будущий месяц, данных нет, кэшируем пустоту и выходим
    if start_date > date.today():
        _MONTHLY_CACHE[cache_key] = {}
        return

    # Ограничиваем конец текущей датой (чтобы не просить курсы из будущего)
    if end_date > date.today():
        end_date = date.today()

    fmt_start = start_date.strftime("%Y-%m-%d")
    fmt_end = end_date.strftime("%Y-%m-%d")

    # Формируем запрос диапазона (Table A - средние курсы)
    url = f"https://api.nbp.pl/api/exchangerates/rates/a/{currency}/{fmt_start}/{fmt_end}/?format=json"

    try:
        # print(f"🌐 NBP API Fetch: {currency} for {fmt_start}..{fmt_end}")
        response = requests.get(url, timeout=10)

        rates_map = {}
        if response.status_code == 200:
            data = response.json()
            # Разбираем ответ: [{'no': '...', 'effectiveDate': '2025-01-02', 'mid': 4.1012}, ...]
            for item in data.get("rates", []):
                d_str = item["effectiveDate"]
                rate_val = Decimal(str(item["mid"]))
                rates_map[d_str] = rate_val
        elif response.status_code == 404:
            # 404 для диапазона значит, что в этом диапазоне нет курсов (например, одни праздники или начало месяца)
            # Это нормально, сохраняем пустой словарь
            pass
        else:
            raise NBPRateError(
                CalculationDiagnostic(
                    code="NBP_HTTP_ERROR",
                    message=f"NBP returned HTTP {response.status_code} for {currency}.",
                    currency=currency,
                )
            )

        _MONTHLY_CACHE[cache_key] = rates_map
        _FETCHED_MONTHS.add(cache_key)

    except NBPRateError:
        raise
    except Exception as exc:
        raise NBPRateError(
            CalculationDiagnostic(
                code="NBP_NETWORK_ERROR",
                message=f"Could not fetch NBP rates for {currency}.",
                currency=currency,
            )
        ) from exc


def get_nbp_rate(currency: str, date_str: str) -> Decimal:
    """
    Возвращает курс NBP (средний) для указанной валюты на день,
    ПРЕДШЕСТВУЮЩИЙ указанной дате (правило T-1).
    Использует кэширование по месяцам.
    """
    if currency == "PLN":
        return Decimal("1.0")

    try:
        event_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError as exc:
        raise NBPRateError(
            CalculationDiagnostic(
                code="NBP_INVALID_DATE",
                message=f"Invalid exchange-rate date: {date_str}.",
                date=date_str,
                currency=currency,
            )
        ) from exc

    # Начинаем поиск с T-1
    target_date = event_date - timedelta(days=1)

    # Пытаемся найти курс, отматывая назад до 10 дней
    # (обычно достаточно 3-4 дней для длинных выходных)
    for _ in range(10):
        t_year = target_date.year
        t_month = target_date.month
        t_str = target_date.strftime("%Y-%m-%d")

        # 1. Проверяем, загружен ли этот месяц
        if (currency, t_year, t_month) not in _MONTHLY_CACHE:
            fetch_month_rates(currency, t_year, t_month)

        # 2. Ищем дату в кэше
        month_data = _MONTHLY_CACHE.get((currency, t_year, t_month), {})

        if t_str in month_data:
            return month_data[t_str]

        # Если не нашли, идем на день назад (и на следующей итерации проверим кэш)
        target_date -= timedelta(days=1)

    raise NBPRateError(
        CalculationDiagnostic(
            code="NBP_RATE_MISSING",
            message=f"No NBP rate found for {currency} before {date_str}.",
            date=date_str,
            currency=currency,
        )
    )


def get_rate_for_tax_date(currency, trade_date):
    """Алиас для совместимости"""
    return get_nbp_rate(currency, trade_date)
