import time

import requests
from gcp_util.secrets import get_telegram_user_id
from util.logging_util import setup_logger, log_telegram_message_sent

logger = setup_logger(__name__)

SEND_ATTEMPTS = 3
SEND_TIMEOUT_SECONDS = 10
# Telegram's own retry_after is honoured on 429, but never waited on past this.
MAX_BACKOFF_SECONDS = 10


def _retryable(response: requests.Response) -> bool:
    return response.status_code == 429 or response.status_code >= 500


def _backoff(attempt: int, response: requests.Response | None) -> float:
    if response is not None and response.status_code == 429:
        try:
            retry_after = response.json()["parameters"]["retry_after"]
            return min(float(retry_after), MAX_BACKOFF_SECONDS)
        except (ValueError, KeyError, TypeError):
            pass
    return float(2 ** attempt)


class TelegramBot:
    def __init__(self, token: str):
        self._api_url = f"https://api.telegram.org/bot{token}"
        self._my_user_id = get_telegram_user_id()

    def send_message(self, chat_id: int, message: str) -> bool:
        """Send ``message``, retrying transient failures; return whether it got through.

        Never raises: these are alerts sent from scheduled jobs, and a Telegram
        hiccup shouldn't take the job down with it. A message that can't be
        delivered is logged instead.
        """
        response_data = {"chat_id": chat_id, "text": message}
        log_telegram_message_sent(logger, str(chat_id), message)
        for attempt in range(SEND_ATTEMPTS):
            response = None
            try:
                response = requests.post(
                    f"{self._api_url}/sendMessage", json=response_data, timeout=SEND_TIMEOUT_SECONDS
                )
                if response.ok:
                    return True
                if not _retryable(response):
                    logger.error("Telegram rejected message (HTTP %d): %s", response.status_code, response.text)
                    return False
                problem = f"HTTP {response.status_code}"
            except requests.RequestException as e:
                problem = repr(e)
            if attempt + 1 < SEND_ATTEMPTS:
                delay = _backoff(attempt, response)
                logger.warning("Telegram send failed (%s), retrying in %.0fs", problem, delay)
                time.sleep(delay)
        logger.error("Gave up sending Telegram message after %d attempts (%s): %s", SEND_ATTEMPTS, problem, message)
        return False

    def send_message_to_me(self, message: str) -> bool:
        print(message)
        return self.send_message(self._my_user_id, message)

    def get_updates(self, offset: int = 0) -> list[dict]:
        resp_json = requests.get(
            f"{self._api_url}/getUpdates", json={"offset": offset}
        ).json()
        return resp_json.get("result", [])
