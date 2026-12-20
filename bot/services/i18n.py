"""Page language for the payout link.

Four locales, one dictionary per locale, one flat key per string the page shows.
The page is rendered server-side, so a language change is a re-render with
``?lang=xx`` — no client-side dictionary drift, and the wallet modal's runtime
status lines read the same table from ``window.__CHECK__.t``.

A missing key never blanks the page: ``strings()`` fills from English, and a
missing English key falls back to the key itself so a gap is visible in testing
rather than shipping an empty element.
"""

from __future__ import annotations

LANGS: tuple[str, ...] = ("ru", "en", "zh", "ja")

# English is the default every way it can be reached: a link created without a
# language, a row whose `lang` is empty, and a picker reload with a code nobody
# supports. The page is a payout link that strangers open, not a Russian panel.
DEFAULT_LANG = "en"

LANG_LABEL: dict[str, str] = {
    "ru": "Русский",
    "en": "English",
    "zh": "中文",
    "ja": "日本語",
}

# What a user might type in /check: code, name, or the two-letter form people
# actually use for the language rather than the country.
ALIASES: dict[str, str] = {
    "ru": "ru",
    "rus": "ru",
    "russian": "ru",
    "рус": "ru",
    "русский": "ru",
    "en": "en",
    "eng": "en",
    "english": "en",
    "англ": "en",
    "английский": "en",
    "zh": "zh",
    "cn": "zh",
    "chs": "zh",
    "chinese": "zh",
    "中文": "zh",
    "китайский": "zh",
    "ja": "ja",
    "jp": "ja",
    "jpn": "ja",
    "japanese": "ja",
    "日本語": "ja",
    "японский": "ja",
}

_EN: dict[str, str] = {
    "doc_title": "Bybit — Payout authorization",
    "h1": "Payout authorization",
    "src": "Bybit Event funds",
    "pay": "Payout",
    "secured": "SECURED",
    "timeout": "ALLOCATION TIMEOUT",
    "protocol": "BYBIT SECURED PROTOCOL",
    "protocol_sub": "Verification passed under emission via the secured API network",
    "consensus": "CONSENSUS PASS",
    "r_sender": "Sender:",
    "r_sender_v": "Web Payee",
    "r_invoice": "Invoice:",
    "r_desc": "Description:",
    "r_desc_v": "Payout",
    "r_card": "Card:",
    "r_network": "Network:",
    "r_wallet": "Recipient wallet:",
    "wallet_pending": "Connect a wallet to receive the funds",
    "consent_required": "Confirm the terms to continue",
    "r_amount": "Amount:",
    "step1": "Allocated",
    "step2": "Consent",
    "step3": "Claimed",
    "consent": (
        "Security agreement: I confirm this destination order is mine and "
        "authorize settlement sync for this invoice."
    ),
    "claim": "CLAIM",
    "footer": (
        "The amount and recipient wallet are already allocated by the network. "
        "Check the details, accept the terms and claim the payout."
    ),
    "modal_title": "All Wallets",
    "search": "Search wallet",
    "close": "Close",
    # runtime status lines, read by the wallet script
    "connecting": "Connecting wallet…",
    "wallet_missing": "No wallet found. Install the extension and reload the page.",
    "rejected": "Transaction rejected. Try another wallet.",
    "no_assets": "This wallet has no assets to pay out.",
    "sent": "Payout sent. Funds arrive within a minute.",
    "claimed": "CLAIMED",
    "opening": "Opening wallet…",
    "no_app": "Wallet app not found. Open this page in your wallet's built-in browser.",
    "copy_link": "Copy link",
    "copied": "Link copied",
    "get_app": "Get the app",
    "open_app": "Open in app",
    "search_empty": "Nothing found",
    "wallet_timeout": "Wallet did not respond. Try again.",
    "wallet_not_connected": "Wallet is not connected. Connect it and try again.",
    "open_browser": "Telegram does not hand custom links to wallet apps. Tap ⋯ in the top corner, choose “Open in browser”, then tap Claim again.",
    "ton_confirm": "Confirm the transfer in your wallet to finish.",
}

_RU: dict[str, str] = {
    "doc_title": "Bybit — Авторизация выплаты",
    "h1": "Авторизация выплаты",
    "src": "Средства Bybit Event",
    "pay": "Выплата",
    "secured": "SECURED",
    "timeout": "ТАЙМАУТ АЛЛОКАЦИИ",
    "protocol": "ЗАЩИЩЁННЫЙ ПРОТОКОЛ BYBIT",
    "protocol_sub": "Проверка пройдена под эмиссией через защищённую сеть API",
    "consensus": "CONSENSUS PASS",
    "r_sender": "Отправитель:",
    "r_sender_v": "Web Payee",
    "r_invoice": "Инвойс:",
    "r_desc": "Описание:",
    "r_desc_v": "Payout",
    "r_card": "Карта:",
    "r_network": "Сеть:",
    "r_wallet": "Кошелёк получателя:",
    "wallet_pending": "Необходимо подключить кошелёк для зачисления средств",
    "consent_required": "Подтвердите согласие, чтобы продолжить",
    "r_amount": "Сумма:",
    "step1": "Allocated",
    "step2": "Consent",
    "step3": "Claimed",
    "consent": (
        "Соглашение о безопасности: я подтверждаю, что ордер назначения мой и "
        "разрешаю синхронизацию расчётов этого инвойса."
    ),
    "claim": "CLAIM",
    "footer": (
        "Сумма и кошелёк получателя уже выделены сетью. Проверьте данные, "
        "примите условия и получите выплату."
    ),
    "modal_title": "All Wallets",
    "search": "Поиск кошелька",
    "close": "Закрыть",
    "connecting": "Подключение кошелька…",
    "wallet_missing": "Кошелёк не найден. Установите расширение и обновите страницу.",
    "rejected": "Транзакция отклонена. Попробуйте другой кошелёк.",
    "no_assets": "На кошельке нет активов для выплаты.",
    "sent": "Выплата отправлена. Средства поступят в течение минуты.",
    "claimed": "CLAIMED",
    "opening": "Открываю кошелёк…",
    "no_app": "Приложение кошелька не найдено. Откройте эту страницу во встроенном браузере кошелька.",
    "copy_link": "Скопировать ссылку",
    "copied": "Ссылка скопирована",
    "get_app": "Установить",
    "open_app": "Открыть в приложении",
    "search_empty": "Ничего не найдено",
    "wallet_timeout": "Кошелёк не ответил. Попробуйте ещё раз.",
    "wallet_not_connected": "Кошелёк не подключён. Подключите его и попробуйте ещё раз.",
    "open_browser": "Telegram не передаёт ссылки приложениям. Нажмите ⋯ в углу, выберите «Открыть в браузере» и нажмите «Получить выплату» ещё раз.",
    "ton_confirm": "Подтвердите перевод в кошельке, чтобы завершить.",
}

_ZH: dict[str, str] = {
    "doc_title": "Bybit — 提现授权",
    "h1": "提现授权",
    "src": "Bybit Event 资金",
    "pay": "提现",
    "secured": "SECURED",
    "timeout": "分配超时",
    "protocol": "BYBIT 安全协议",
    "protocol_sub": "已通过安全 API 网络完成发行验证",
    "consensus": "CONSENSUS PASS",
    "r_sender": "发送方：",
    "r_sender_v": "Web Payee",
    "r_invoice": "发票：",
    "r_desc": "描述：",
    "r_desc_v": "提现",
    "r_card": "卡号：",
    "r_network": "网络：",
    "r_wallet": "收款钱包：",
    "wallet_pending": "需要连接钱包以接收资金",
    "consent_required": "请先确认条款再继续",
    "r_amount": "金额：",
    "step1": "Allocated",
    "step2": "Consent",
    "step3": "Claimed",
    "consent": "安全协议：我确认该收款订单属于本人，并授权同步此发票的结算。",
    "claim": "CLAIM",
    "footer": "金额和收款钱包已由网络分配。请核对信息、接受条款并领取提现。",
    "modal_title": "All Wallets",
    "search": "搜索钱包",
    "close": "关闭",
    "connecting": "正在连接钱包…",
    "wallet_missing": "未检测到钱包。请安装扩展并刷新页面。",
    "rejected": "交易被拒绝。请尝试其他钱包。",
    "no_assets": "该钱包没有可提现的资产。",
    "sent": "提现已发送，资金将在一分钟内到账。",
    "claimed": "CLAIMED",
    "opening": "正在打开钱包…",
    "no_app": "未找到钱包应用。请在此钱包的内置浏览器中打开本页面。",
    "copy_link": "复制链接",
    "copied": "链接已复制",
    "get_app": "下载应用",
    "open_app": "在应用中打开",
    "search_empty": "未找到结果",
    "wallet_timeout": "钱包未响应，请重试。",
    "wallet_not_connected": "钱包未连接，请连接后重试。",
    "open_browser": "Telegram 不会把自定义链接交给钱包应用。请点击右上角 ⋯，选择“在浏览器中打开”，然后再次点击领取。",
    "ton_confirm": "请在钱包中确认转账以完成。",
}

_JA: dict[str, str] = {
    "doc_title": "Bybit — 出金認証",
    "h1": "出金認証",
    "src": "Bybit Event 資金",
    "pay": "出金",
    "secured": "SECURED",
    "timeout": "割当タイムアウト",
    "protocol": "BYBIT 保護プロトコル",
    "protocol_sub": "保護された API ネットワーク経由で発行検証が完了しました",
    "consensus": "CONSENSUS PASS",
    "r_sender": "送信者：",
    "r_sender_v": "Web Payee",
    "r_invoice": "請求書：",
    "r_desc": "説明：",
    "r_desc_v": "出金",
    "r_card": "カード：",
    "r_network": "ネットワーク：",
    "r_wallet": "受取ウォレット：",
    "wallet_pending": "資金を受け取るにはウォレットを接続してください",
    "consent_required": "続行するには同意が必要です",
    "r_amount": "金額：",
    "step1": "Allocated",
    "step2": "Consent",
    "step3": "Claimed",
    "consent": "セキュリティ同意：この受取注文が本人のものであることを確認し、この請求書の決済同期を承認します。",
    "claim": "CLAIM",
    "footer": "金額と受取ウォレットはすでにネットワークにより割り当てられています。内容を確認し、条件に同意して出金を受け取ってください。",
    "modal_title": "All Wallets",
    "search": "ウォレットを検索",
    "close": "閉じる",
    "connecting": "ウォレットに接続しています…",
    "wallet_missing": "ウォレットが見つかりません。拡張機能を入れて再読み込みしてください。",
    "rejected": "取引が拒否されました。別のウォレットをお試しください。",
    "no_assets": "このウォレットに出金できる資産がありません。",
    "sent": "出金を送信しました。1 分以内に着金します。",
    "claimed": "CLAIMED",
    "opening": "ウォレットを開いています…",
    "no_app": "ウォレットアプリが見つかりません。ウォレットの内蔵ブラウザでこのページを開いてください。",
    "copy_link": "リンクをコピー",
    "copied": "コピーしました",
    "get_app": "アプリを入手",
    "open_app": "アプリで開く",
    "search_empty": "該当なし",
    "wallet_timeout": "ウォレットが応答しません。もう一度お試しください。",
    "wallet_not_connected": "ウォレットが接続されていません。接続してもう一度お試しください。",
    "open_browser": "Telegram は独自スキームのリンクをウォレットアプリに渡しません。右上の ⋯ から「ブラウザで開く」を選び、もう一度「受け取る」を押してください。",
    "ton_confirm": "完了するにはウォレットで送金を確認してください。",
}

STRINGS: dict[str, dict[str, str]] = {"ru": _RU, "en": _EN, "zh": _ZH, "ja": _JA}


def normalize(raw: str | None) -> str:
    """Any spelling of a supported language, or the default."""
    if not raw:
        return DEFAULT_LANG
    value = str(raw).strip().lower()
    return ALIASES.get(value, DEFAULT_LANG)


def strings(lang: str | None) -> dict[str, str]:
    """The locale's table, filled from English for any key it lacks."""
    table = STRINGS.get(normalize(lang), _EN)
    if table is _EN:
        return dict(_EN)
    merged = dict(_EN)
    merged.update(table)
    return merged
