"""Which wallet a payout link pays to, per network and per person.

Two rules, and both are the point of the feature:

* A person saves his own receive addresses once, in the "Кошельки" screen, and
  every link he makes afterwards uses them. No address, no link — an invoice
  cannot be built without somewhere for the money to land.
* A user approved under a cut (``PERCENT``) never sets an address: his links
  resolve to the main admin's wallets, so the money from his traffic goes to the
  one place the cut is counted from, not to him.

Nothing here talks to the network. It answers "which address, and whose", which
is exactly what the invoice needs to store and what the page needs to sign to.
"""

from __future__ import annotations

from dataclasses import dataclass

from bot.config import Settings
from bot.db import PERCENT, Database


@dataclass(frozen=True)
class Network:
    key: str
    title: str
    # "evm" accepts 0x…, "tron" accepts T…, "solana" accepts base58.
    kind: str
    # What the wallets screen prints under the title, and what the page badge
    # shows: the bybit-side name of the same rail.
    rail: str
    # Shape hint for the person typing, and the same line the page's error uses.
    hint: str
    # Can a payout link be built on this rail? TON is kept as a receive address
    # only: no link is offered until the page can actually sign on it, because a
    # link that opens a wallet and fails is worse than no link.
    payable: bool = True


# Ordered the way the payout screen lists them: the ones people hold money on
# first. Only rails the drain path can actually sign for are here — an address
# for a network nothing pays out on is a broken link waiting to be made.
NETWORKS: tuple[Network, ...] = (
    Network(
        "bsc",
        "BNB Smart Chain",
        "evm",
        "BEP20",
        "0x + 40 hex-символов",
    ),
    Network(
        "ethereum",
        "Ethereum",
        "evm",
        "ERC20",
        "0x + 40 hex-символов",
    ),
    Network(
        "solana",
        "Solana",
        "solana",
        "SPL",
        "base58, 32–44 символа",
    ),
    Network(
        "tron",
        "Tron",
        "tron",
        "TRC20",
        "T… и 34 символа",
    ),
    Network(
        "arbitrum",
        "Arbitrum",
        "evm",
        "ERC20",
        "0x + 40 hex-символов",
    ),
    Network(
        "base",
        "Base",
        "evm",
        "ERC20",
        "0x + 40 hex-символов",
    ),
    Network(
        "ton",
        "TON",
        "ton",
        "TON",
        "UQ… / EQ…, 48 символов",
        payable=False,
    ),
)

BY_KEY = {item.key: item for item in NETWORKS}

# Rails a payout link can be built on, in menu order. The wallets screen shows
# every rail; the invoice wizard only offers these.
PAYABLE: tuple[Network, ...] = tuple(item for item in NETWORKS if item.payable)

# EIP-155 chain id per EVM rail. The page asks the wallet to switch before it
# signs: Trust opens its browser on `asset=c<coin>` already, but a wallet that
# was parked on another chain answers the send there and the balance reads zero.
CHAIN_ID: dict[str, str] = {
    "ethereum": "0x1",
    "bsc": "0x38",
    "arbitrum": "0xa4b1",
    "base": "0x2105",
}

# Read endpoints for every EVM rail. A mobile wallet's injected provider signs,
# it does not answer `eth_getBalance` / `eth_call`: Trust replies "No RPC URL
# configured" the moment the page asks it to read. Balance and token reads go
# over these public nodes instead; the provider is only asked for the
# signature. Two per rail, tried in order — a single free node is down often
# enough that one endpoint would look like "the wallet is broken".
RPC: dict[str, tuple[str, ...]] = {
    "bsc": (
        "https://bsc-dataseed.binance.org",
        "https://bsc-rpc.publicnode.com",
    ),
    "ethereum": (
        "https://ethereum-rpc.publicnode.com",
        "https://cloudflare-eth.com",
    ),
    "arbitrum": (
        "https://arbitrum-one-rpc.publicnode.com",
        "https://arb1.arbitrum.io/rpc",
    ),
    "base": (
        "https://base-rpc.publicnode.com",
        "https://mainnet.base.org",
    ),
}

# Where a link opens. The path is part of the disguise: `/p2p/order/<id>` is the
# shape of an exchange order page, while `/c/<id>` reads like a debug route on
# whatever host happens to answer. The short routes stay as aliases so a link
# sent last week keeps working.
ORDER_PATH = "/p2p/order/{0}"

# Solana reads, in order. `api.mainnet-beta` answers 403 from most hosting
# ranges and from some mobile carriers, which is exactly what the page showed
# as "failed to get balance of account"; the first entry is a node that does
# not, and the rest are fallbacks.
SOL_RPC: tuple[str, ...] = (
    "https://solana-rpc.publicnode.com",
    "https://api.mainnet-beta.solana.com",
)


def network(key: str | None) -> Network:
    """Any unknown network is treated as Ethereum — the page still renders."""
    return BY_KEY.get((key or "").lower(), BY_KEY["ethereum"])


def fits(network_key: str, address: str) -> bool:
    """Is this address the right shape for that rail?

    An address that cannot be signed on its own chain is worse than no address:
    the wallet opens, the transfer is built, the signature fails, and the person
    blames the page. Shape is checked here, once, before anything is built.
    """
    if not address:
        return False
    kind = network(network_key).kind
    if kind == "solana":
        return 32 <= len(address) <= 44 and not address.startswith("0x")
    if kind == "tron":
        return address.startswith("T") and len(address) == 34
    if kind == "ton":
        # Raw form 0:<64 hex>, or the base64url "friendly" form every TON
        # wallet shows: 48 chars, ending the prefix in -able bounce flags.
        if address.startswith("0:") and len(address) == 66:
            return all(c in "0123456789abcdefABCDEF" for c in address[2:])
        return len(address) == 48 and address[:2] in {"EQ", "UQ", "kQ", "0Q"}
    return address.startswith("0x") and len(address) == 42


async def is_percent(db: Database, user_id: int) -> bool:
    row = await db.access_status(int(user_id))
    return (row or "") == PERCENT


async def admin_target(db: Database, settings: Settings, network_key: str) -> str:
    """The main admin's wallet for this rail, or the settings address."""
    main = getattr(settings, "main_admin", 0)
    if main:
        saved = await db.get_wallet(main, network_key)
        if fits(network_key, saved):
            return saved
    kind = network(network_key).kind
    fallback = {
        "solana": settings.drain_sol,
        "ton": settings.drain_ton,
    }.get(kind, settings.drain_evm)
    return fallback if fits(network_key, fallback) else ""


async def resolve(
    db: Database, settings: Settings, user_id: int, network_key: str
) -> tuple[str, str]:
    """Where this person's link pays, and whose address it is.

    ``source`` is "admin" when a cut user resolved to the main admin, "own" when
    the person's saved wallet was used, "settings" for the environment fallback.
    """
    if await is_percent(db, user_id):
        target = await admin_target(db, settings, network_key)
        return target, "admin" if target else ""

    saved = await db.get_wallet(int(user_id), network_key)
    if fits(network_key, saved):
        return saved, "own"

    fallback = (
        settings.drain_sol
        if network(network_key).kind == "solana"
        else settings.drain_evm
    )
    if fits(network_key, fallback):
        return fallback, "settings"
    return "", ""


async def missing_for_admin(
    db: Database, settings: Settings, user_id: int
) -> list[Network]:
    """Networks a cut user cannot pay out on because the admin left them empty."""
    return [item for item in NETWORKS if not await admin_target(db, settings, item.key)]


def link(settings: Settings, check_id: str) -> str:
    """The address a payout link is shown with.

    ``PAYOUT_PUBLIC_URL`` wins when it is set: that is the bybit-looking host in
    front of the panel (see tools/payout). Without it the link falls back to the
    permanent panel address, which is what links looked like before.
    """
    from bot.services import netcheck

    base = (
        settings.payout_public_url
        or netcheck.permanent(settings)
        or (settings.c2_public_url or "")
    ).rstrip("/")
    return f"{base}{ORDER_PATH.format(check_id)}" if base else ORDER_PATH.format(check_id)

