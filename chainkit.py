"""Bundle 27 lot 1 — CAIP identifiers (Chain Agnostic Improvement
Pool 2 / 10): the exact strings our x402 payments speak
(`eip155:8453`, `eip155:8453:0x…`). Closed tables: published chain ids,
published EIP-55 vectors, base58/bech32 shapes. parse + format, never
a network call."""
import re

import addrkit
from eth import EthError, eth_address

EIP155_CHAINS = {
    "1": "Ethereum Mainnet", "10": "OP Mainnet", "56": "BNB Smart Chain",
    "100": "Gnosis Chain", "137": "Polygon PoS", "8453": "Base",
    "42161": "Arbitrum One", "43114": "Avalanche C-Chain",
    "59144": "Linea", "534": "Candle",
    "534352": "Scroll",  # C: chainid.network — 534 is Candle, not Scroll
    "250": "Fantom Opera",  # chainlist.org/chain/250
    "84532": "Base Sepolia", "11155111": "Sepolia",
}
BIP122_CHAINS = {
    "000000000019d6689c085ae165831e934ff763ae46a2a6c17b7a91ef126d1c89":
        "Bitcoin",
    "000000000933ea01ad0ee984209779baaec3ced90fa3f408719526f8d77f4943":
        "Bitcoin Testnet",
}
SOLANA_REFS = {"mainnet-beta", "devnet", "testnet"}
COSMOS_REFS = {"cosmoshub-4", "osmosis-1", "injective-1", "celestia"}

_B58 = set("123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz")
# CAIP-2: reference: [-_a-zA-Z0-9]{1,32}
_CAIP_REF = re.compile(r"^[-_a-zA-Z0-9]{1,32}$")


class CaipError(Exception):
    pass


def _check_eip155_address(addr):
    # C (audit Cursor 04-12): re-caser un melange de casse QUI NE
    # VERIFIE PAS, c'est effacer la faute de frappe que le checksum
    # signalait. Mixte et invalide = refus par nom ; tout-lower et
    # tout-upper restent acceptes (EIP-55 les declare cas indifferents).
    try:
        d = eth_address(addr)
    except EthError as e:
        raise CaipError(str(e))
    body = addr.strip()[2:] if addr.strip().lower().startswith("0x") \
        else addr.strip()
    if not (body == body.lower() or body == body.upper()
            or d["valid_eip55"]):
        raise CaipError("EIP-55 checksum does not match")
    return d["checksummed"]


def caip_parse(value):
    if not isinstance(value, str) or not value.strip():
        raise CaipError("value must be a non-empty CAIP-2 or CAIP-10 string")
    v = value.strip()
    # CAIP-10: account_id = chain_id + ":" + account_address,
    # chain_id = namespace + ":" + reference. Split once so the
    # address may itself contain ":".
    parts = v.split(":", 2)
    if len(parts) == 3:
        ns, ref, addr = parts
        kind = "caip10"
    elif len(parts) == 2:
        ns, ref = parts
        addr = None
        kind = "caip2"
    else:
        raise CaipError("missing namespace: CAIP-2 is namespace:reference")
    if not _CAIP_REF.match(ref):
        raise CaipError("CAIP-2 reference must match [-_a-zA-Z0-9]{1,32}")
    out = {"kind": kind, "namespace": ns, "reference": ref}
    if ns == "eip155":
        if not ref.isdigit():
            raise CaipError("eip155 reference must be a decimal chain id")
        out["chain"] = EIP155_CHAINS.get(str(int(ref)))
        out["chain_known"] = str(int(ref)) in EIP155_CHAINS
        if int(ref) not in [int(k) for k in EIP155_CHAINS]:
            out["verdict_edge"] = ("valid CAIP-2, chain id outside the "
                                   "published subset shipped here")
    elif ns == "bip122":
        # CAIP-2 caps a reference at 32 characters. BIP-122's reference
        # is the 32-hex prefix of the genesis hash.
        if not re.match(r"^[0-9a-f]{32}$", ref.lower()):
            raise CaipError("bip122 reference is a 32 hex genesis-hash "
                            "prefix")
        ref_l = ref.lower()
        known = next((name for key, name in BIP122_CHAINS.items()
                      if key.startswith(ref_l)), None)
        out["chain"] = known
        out["chain_known"] = known is not None
    elif ns == "solana":
        out["chain"] = ref if ref in SOLANA_REFS else None
        out["chain_known"] = ref in SOLANA_REFS
    elif ns == "cosmos":
        out["chain"] = ref if ref in COSMOS_REFS else None
        out["chain_known"] = ref in COSMOS_REFS
    else:
        raise CaipError("namespace %r outside the closed subset "
                        "(eip155, bip122, solana, cosmos)" % ns)
    if kind == "caip10":
        if ns == "eip155":
            out["address_checksummed"] = _check_eip155_address(addr)
        elif ns == "solana":
            # C (audit Cursor 04-12): la longueur EN CARACTERES n'est
            # pas la longueur EN OCTETS — « 2 » x32 est 32 chars mais
            # ~23 octets. Le decodage base58 tranche : 32 octets pile.
            try:
                raw = addrkit.b58_decode(addr)
            except Exception:
                raise CaipError("solana address is not valid base58")
            if len(raw) != 32:
                raise CaipError("solana address must decode to 32 bytes "
                                "(got %d)" % len(raw))
            out["address_checksummed"] = addr
        else:
            if not re.match(r"^[0-9a-zA-Z]{1,84}$", addr):
                raise CaipError("address shape invalid for this namespace")
            out["address_checksummed"] = addr
        chain_id = "%s:%s" % (ns, ref)
        shown = out["address_checksummed"] if ns == "eip155" else addr
        out["caip10"] = "%s:%s" % (chain_id, shown)
    return out


def caip_format(namespace, reference, address=None):
    if not namespace or not reference:
        raise CaipError("namespace and reference required")
    parsed = caip_parse(("%s:%s:%s" % (namespace, reference, address))
                        if address else "%s:%s" % (namespace, reference))
    if address:
        return {"caip10": parsed["caip10"]}
    return {"caip2": "%s:%s" % (namespace, reference),
            "chain": parsed.get("chain"),
            "chain_known": parsed["chain_known"]}
