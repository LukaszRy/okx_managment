"""
Wrapper wokół oficjalnego SDK OKX (pip install python-okx, pakiet `okx`).

Dlaczego SDK firmowe a nie własna implementacja HMAC:
  - podpisywanie żądań, format timestampu i nagłówki są zaimplementowane
    i przetestowane przez zespół OKX (mniej miejsca na subtelne błędy,
    np. niespójny timestamp przy dwóch wywołaniach now() w jednej linii)
  - automatycznie aktualizowane wraz ze zmianami w API OKX

Ten plik zachowuje identyczny interfejs publiczny (te same nazwy metod,
zwracające listę słowników z pola "data"), jaki miała poprzednia ręczna
implementacja - dzięki temu sync_service.py i routery nie wymagają zmian.
"""
from __future__ import annotations

from typing import Any

from okx.Account import AccountAPI
from okx.Funding import FundingAPI
from okx.Trade import TradeAPI
from okx.MarketData import MarketAPI
from okx.Finance.Savings import SavingsAPI
from okx.Finance.StakingDefi import StakingDefiAPI
from okx.exceptions import OkxAPIException, OkxParamsException, OkxRequestException

from app.config import settings


class OKXAPIError(Exception):
    """Błąd zwrócony przez API OKX (kod != "0"). Zachowuje interfejs poprzedniej wersji."""

    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"OKX API error {code}: {message}")


def _translate_exceptions(func):
    """Dekorator zamieniający wyjątki SDK OKX na nasz OKXAPIError (stabilny interfejs dla reszty aplikacji)."""

    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except OkxAPIException as exc:
            raise OKXAPIError(str(exc.code), exc.message) from exc
        except (OkxParamsException, OkxRequestException) as exc:
            raise OKXAPIError("?", str(exc)) from exc

    return wrapper


class OKXClient:
    def __init__(self) -> None:
        self.api_key = settings.okx_api_key
        self.secret_key = settings.okx_secret_key
        self.passphrase = settings.okx_passphrase
        self.demo_mode = settings.okx_demo_mode == "1"
        # SDK OKX: flag "0" = produkcja (live), "1" = demo trading
        self._flag = "1" if self.demo_mode else "0"
        self._domain = settings.okx_base_url

        common_kwargs = dict(
            api_key=self.api_key,
            api_secret_key=self.secret_key,
            passphrase=self.passphrase,
            flag=self._flag,
            domain=self._domain,
            debug=False,
        )

        self._account = AccountAPI(**common_kwargs)
        self._funding = FundingAPI(**common_kwargs)
        self._trade = TradeAPI(**common_kwargs)
        self._market = MarketAPI(**common_kwargs)
        self._savings = SavingsAPI(**common_kwargs)
        self._staking_defi = StakingDefiAPI(**common_kwargs)

    @staticmethod
    def _extract_data(response: dict[str, Any]) -> list[dict[str, Any]]:
        """SDK zwraca już zdekodowany JSON; sprawdzamy kod i wyciągamy 'data'."""
        code = response.get("code")
        if code not in ("0", 0, None):
            raise OKXAPIError(str(code), response.get("msg", "Unknown error"))
        return response.get("data", [])

    # ------------------------------------------------------------------ #
    # Endpointy publiczne
    # ------------------------------------------------------------------ #
    @_translate_exceptions
    def get_server_time(self) -> str:
        from okx.PublicData import PublicAPI

        public = PublicAPI(domain=self._domain, debug=False)
        data = self._extract_data(public.get_system_time())
        return data[0]["ts"]

    @_translate_exceptions
    def get_candles(self, inst_id: str, bar: str = "1D", limit: int = 100):
        """Świece historyczne. bar np. '1m','5m','1H','4H','1D','1W'."""
        response = self._market.get_candlesticks(instId=inst_id, bar=bar, limit=str(limit))
        return self._extract_data(response)

    @_translate_exceptions
    def get_ticker(self, inst_id: str):
        data = self._extract_data(self._market.get_ticker(instId=inst_id))
        return data[0] if data else None

    @_translate_exceptions
    def get_tickers(self, inst_type: str = "SPOT"):
        return self._extract_data(self._market.get_tickers(instType=inst_type))

    # ------------------------------------------------------------------ #
    # Endpointy prywatne - konto
    # ------------------------------------------------------------------ #
    @_translate_exceptions
    def get_account_balance(self, ccy: str | None = None):
        """Saldo konta tradingowego (unified account)."""
        return self._extract_data(self._account.get_account_balance(ccy=ccy or ""))

    @_translate_exceptions
    def get_funding_balance(self, ccy: str | None = None):
        """Saldo konta funding (portfela)."""
        return self._extract_data(self._funding.get_balances(ccy=ccy or ""))

    @_translate_exceptions
    def get_bills(self, limit: int = 100, inst_type: str | None = None):
        """Historia rachunku - depozyty, wypłaty, opłaty, itd. (ostatnie 7 dni)."""
        return self._extract_data(
            self._account.get_account_bills(instType=inst_type or "", limit=str(limit))
        )

    @_translate_exceptions
    def get_bills_archive(self, limit: int = 100, inst_type: str | None = None):
        """Historia rachunku - archiwum (do 1 roku wstecz)."""
        return self._extract_data(
            self._account.get_account_bills_archive(instType=inst_type or "", limit=str(limit))
        )

    # ------------------------------------------------------------------ #
    # Endpointy prywatne - transakcje (spot trades)
    # ------------------------------------------------------------------ #
    @_translate_exceptions
    def get_orders_history(
        self, inst_type: str = "SPOT", limit: int = 100, after: str | None = None
    ):
        """Historia zamkniętych zleceń (ostatnie 7 dni)."""
        return self._extract_data(
            self._trade.get_orders_history(
                instType=inst_type, limit=str(limit), after=after or ""
            )
        )

    @_translate_exceptions
    def get_orders_history_archive(
        self, inst_type: str = "SPOT", limit: int = 100, after: str | None = None
    ):
        """Historia zamkniętych zleceń - archiwum (do 3 lat wstecz)."""
        return self._extract_data(
            self._trade.get_orders_history_archive(
                instType=inst_type, limit=str(limit), after=after or ""
            )
        )

    @_translate_exceptions
    def get_fills_history(
        self, inst_type: str = "SPOT", limit: int = 100, after: str | None = None
    ):
        """Historia wypełnień (transakcji) z ostatnich 3 miesięcy."""
        return self._extract_data(
            self._trade.get_fills_history(
                instType=inst_type, limit=str(limit), after=after or ""
            )
        )

    # ------------------------------------------------------------------ #
    # Endpointy prywatne - Earn / staking
    # ------------------------------------------------------------------ #
    @_translate_exceptions
    def get_simple_earn_balance(self, ccy: str | None = None):
        """Salda Simple Earn Flexible."""
        return self._extract_data(self._savings.get_saving_balance(ccy=ccy or ""))

    @_translate_exceptions
    def get_staking_defi_orders_active(self):
        """Aktywne pozycje ETH/SOL staking i innych produktów strukturyzowanych."""
        return self._extract_data(self._staking_defi.get_activity_orders(state="8"))

    @_translate_exceptions
    def get_staking_defi_orders_history(self, limit: int = 100):
        return self._extract_data(self._staking_defi.get_orders_history(limit=str(limit)))


okx_client = OKXClient()
