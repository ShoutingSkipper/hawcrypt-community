"""HawCrypt risk model (dossier sections 9 and 15).

One versioned model interprets the normalized evidence from every scanner. Scanners
report facts (algorithm, purpose, observation type); this module decides quantum
relevance, a migration candidate and a review priority.

Rules that the tests pin down:
- Purpose drives migration. Signatures move to ML-DSA/SLH-DSA, key establishment and
  encryption move to ML-KEM. Hashes, MACs and symmetric ciphers are not Shor targets.
- An unknown purpose never receives an automatic migration target.
- A skipped or failed probe is `unknown`, never quantum-safe.
- Risk levels are migration priorities. They do not claim present-day exploitability.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

RISK_MODEL_VERSION = "hawcrypt-risk/2.0.0"

FIPS_203 = "FIPS 203 ML-KEM"
FIPS_204 = "FIPS 204 ML-DSA"
FIPS_205 = "FIPS 205 SLH-DSA"

PURPOSES = {"signature", "key_establishment", "encryption", "authentication", "hashing", "MAC",
            "KDF", "certificate", "protocol", "unknown", "not_applicable"}
OBSERVATION_TYPES = {"observed", "advertised", "negotiated", "static_inferred",
                     "manually_confirmed", "unknown"}
CONFIDENCE = {"confirmed", "high", "medium", "low", "unknown"}
RISKS = ["critical", "high", "medium", "low", "none", "unknown"]

PQC_KEX = re.compile(r"MLKEM|ML-KEM|KYBER|SNTRUP", re.I)
PQC_SIG = re.compile(r"ML-?DSA|SLH-?DSA|DILITHIUM|SPHINCS|FALCON|FN-?DSA", re.I)
SHOR_PUBLIC_KEY = re.compile(r"^(RSA|DSA|DH|DHE|FFDH|EC|ECDSA|ECDH|ECDHE|ED25519|ED448|EDDSA|X25519|X448|"
                             r"SECP\d+R1|P-?\d+|BRAINPOOL.*|CURVE25519.*|DIFFIE-HELLMAN.*|ECDH-.*|ECDSA-.*|"
                             r"SSH-RSA|SSH-DSS|SSH-ED25519|RSA-SHA2-.*)$", re.I)
WEAK_CLASSICAL = re.compile(r"MD5|SHA-?1\b|SHA1|RC4|3DES|DES|NULL|EXPORT|ARCFOUR|HMAC-MD5", re.I)


@dataclass(frozen=True)
class Classification:
    risk: str
    relevance: str
    pqc_target: str | None
    action: str
    mapping_basis: str | None = None
    blockers: tuple[str, ...] = field(default_factory=tuple)


def _target_for(purpose: str) -> tuple[str | None, str | None]:
    if purpose in {"key_establishment", "encryption"}:
        return f"{FIPS_203} (hybrid X25519MLKEM768)", f"purpose={purpose}; FIPS 203 replaces key establishment"
    if purpose in {"signature", "certificate", "authentication"}:
        return f"{FIPS_204} (ML-DSA-65) or {FIPS_205}", f"purpose={purpose}; FIPS 204/205 replace signatures"
    return None, None


def classify_use(algorithm: str, purpose: str, context: str = "production") -> Classification:
    """Generic rule for any scanner's normalized (algorithm, purpose) pair."""
    alg = algorithm.strip()
    if PQC_KEX.search(alg) or PQC_SIG.search(alg):
        return Classification("none", f"{alg} is a post-quantum algorithm.", None, "Keep.",
                              "algorithm is a NIST PQC standard or hybrid")
    if WEAK_CLASSICAL.search(alg):
        return Classification("medium", f"{alg} is weak against classical attacks, independent of "
                              "quantum computing.", None, "Replace with SHA-256/AES-256 class primitives.")
    if purpose in {"hashing", "MAC", "KDF"} or re.search(r"SHA-?2|SHA-?3|SHA256|SHA384|SHA512|HMAC|HKDF|"
                                                         r"PBKDF2|BLAKE|AES|CHACHA", alg, re.I):
        if re.search(r"AES-?128|AES_128", alg, re.I):
            return Classification("low", "AES-128 keeps about 64-bit security against Grover's search.",
                                  "AES-256", "Prefer AES-256 for long-lived confidential data.",
                                  "symmetric key length")
        return Classification("none", f"{alg} is not a Shor target; Grover only halves its security margin.",
                              None, "Keep. Review key length and lifecycle.")
    if not SHOR_PUBLIC_KEY.match(alg.replace("_", "-")) and not re.match(r"RSA|EC|DSA|DH|X25519|ED", alg, re.I):
        return Classification("unknown", f"No HawCrypt rule recognises {alg}.", None,
                              "Identify the algorithm before deciding on migration.")
    target, basis = _target_for(purpose)
    if purpose == "unknown" or target is None:
        return Classification(
            "high" if context == "production" else "low",
            f"{alg} is vulnerable to Shor's algorithm, but the scanner could not establish what "
            "it is used for.", None,
            "Investigate the purpose (signature, key establishment or encryption). No migration target "
            "is assigned until the purpose is known.",
            None, ("purpose unknown",))
    if purpose in {"key_establishment", "encryption"}:
        risk = "critical" if context == "production" else "medium"
        rel = (f"{alg} {purpose.replace('_', ' ')} is breakable by a future quantum computer. Encrypted data "
               "captured today could be decrypted later (harvest now, decrypt later).")
        act = "Plan migration to ML-KEM, using a hybrid scheme where the protocol supports it."
    else:
        risk = "high" if context == "production" else "low"
        rel = (f"{alg} {purpose} can be forged once a cryptographically relevant quantum computer exists. "
               "Past data is not exposed; future authenticity is.")
        act = "Plan migration to ML-DSA or SLH-DSA, aligned with PKI and peer support."
    if context != "production":
        act += f" Found in {context} code, so it ranks lower."
    return Classification(risk, rel, target, act, basis)


# ---------- TLS ----------

def classify_key_exchange(name: str) -> Classification:
    n = name.upper()
    if PQC_KEX.search(n):
        hybrid = any(c in n for c in ("X25519", "P256", "SECP256", "P384", "SECP384"))
        return Classification("none", "Post-quantum key establishment negotiated"
                              + (" in hybrid mode with a classical group." if hybrid else "."), None,
                              "Keep. Track library updates for final codepoints.",
                              "negotiated group contains ML-KEM")
    if n in {"RSA", "RSA-KEX"} or n.startswith("RSA_"):
        return Classification(
            "critical", "Static RSA key transport: no forward secrecy, and recorded sessions can be decrypted "
            "once a quantum computer recovers the server key.",
            f"{FIPS_203} (hybrid X25519MLKEM768)", "Disable RSA key transport, then move to hybrid ML-KEM.",
            "purpose=key_establishment; FIPS 203")
    return Classification(
        "critical", f"{name} key establishment relies on discrete logarithms that Shor's algorithm solves. "
        "Recorded sessions are exposed to harvest-now-decrypt-later.",
        f"{FIPS_203} (hybrid X25519MLKEM768)",
        "Enable hybrid X25519MLKEM768 once the TLS stack and clients support it.",
        "purpose=key_establishment; FIPS 203")


def classify_public_key(alg: str, bits: int | None, purpose: str = "certificate") -> Classification:
    a = alg.upper()
    if PQC_SIG.search(a):
        return Classification("none", "Post-quantum signature algorithm.", None, "Keep.", "algorithm is PQC")
    weak = a.startswith("RSA") and bits is not None and bits < 2048
    if a.startswith("RSA") or a in {"DSA", "EC", "ECDSA", "ED25519", "ED448", "EDDSA"}:
        return Classification(
            "high", f"{alg}{'-' + str(bits) if bits else ''} {purpose} key. Signatures can be forged once a "
            "cryptographically relevant quantum computer exists."
            + (" The key is already below classical guidance." if weak else ""),
            f"{FIPS_204} (ML-DSA-65) or {FIPS_205}" if a.startswith("RSA") or a == "DSA"
            else f"{FIPS_204} (ML-DSA-44 or ML-DSA-65)",
            "Plan re-issuance on ML-DSA when your CA and clients support it."
            + (" Replace this key now: it is below 2048 bits." if weak else ""),
            f"purpose={purpose}; FIPS 204", ("CA and client support for ML-DSA certificates",))
    return Classification("unknown", f"Unrecognised public-key algorithm {alg}.", None,
                          "Identify the algorithm before deciding on migration.")


def classify_signature_hash(sig_alg: str) -> Classification | None:
    s = sig_alg.lower()
    if "md5" in s or "sha1" in s:
        return Classification("medium", f"Certificate signed with {sig_alg}. The hash is broken classically, "
                              "independent of quantum risk.", None, "Re-issue with SHA-256 or stronger.")
    return None


def classify_cipher(cipher: str) -> Classification:
    c = cipher.upper()
    if any(x in c for x in ("RC4", "3DES", "DES-CBC", "NULL", "EXPORT")):
        return Classification("medium", f"{cipher} is weak against classical attacks.", None,
                              "Disable this cipher suite.")
    if "AES128" in c or "AES_128" in c:
        return Classification("low", "AES-128 keeps about 64-bit security against Grover's search. NIST still "
                              "accepts it, but AES-256 gives margin for long-lived data.", "AES-256",
                              "Prefer AES-256 suites for long-lived confidential data.", "symmetric key length")
    return Classification("none", f"{cipher} symmetric encryption has adequate quantum margin.", None, "Keep.")


def classify_protocol(version: str) -> Classification:
    v = version.replace("v", "").upper()
    if v in {"SSL2", "SSL3", "SSL2.0", "SSL3.0", "TLS1", "TLS1.0", "TLS1.1"}:
        return Classification("medium", f"{version} is deprecated (RFC 8996).", None, "Disable this protocol version.")
    if v == "TLS1.2":
        return Classification("low", "TLS 1.2 has no standard hybrid post-quantum key exchange path.",
                              "TLS 1.3 with X25519MLKEM768", "Make TLS 1.3 the default; keep 1.2 only for legacy clients.")
    return Classification("none", "TLS 1.3 supports hybrid ML-KEM key exchange.", None, "Keep.")


def probe_not_checked(what: str, reason: str) -> Classification:
    return Classification("unknown", f"{what} was not checked: {reason}. A skipped probe is not evidence "
                          "either way.", None, "Re-run with a capable toolchain to establish the fact.")


# ---------- SSH ----------

def classify_ssh(kind: str, name: str) -> Classification:
    n = name.lower()
    if kind == "kex":
        if "mlkem" in n or "sntrup" in n:
            return Classification("none", f"{name} is a hybrid post-quantum SSH key exchange.", None, "Keep.",
                                  "kex contains ML-KEM or sntrup761")
        if n.startswith("ext-info") or n.startswith("kex-strict"):
            return Classification("none", f"{name} is a protocol extension marker, not an algorithm.", None, "None.")
        weak = "group1" in n or "sha1" in n
        return Classification(
            "critical",
            f"{name} key exchange is breakable by a future quantum computer; recorded SSH sessions are "
            "exposed to harvest-now-decrypt-later." + (" It is also classically deprecated." if weak else ""),
            "mlkem768x25519-sha256 or sntrup761x25519-sha512", "Offer a hybrid PQC key exchange first; "
            "OpenSSH 9.9+ supports mlkem768x25519-sha256.", "purpose=key_establishment; FIPS 203 / hybrid SSH KEX")
    if kind == "hostkey":
        return Classification("high", f"{name} host keys authenticate the server with a quantum-vulnerable "
                              "signature.", None, "Track OpenSSH PQC host-key support; no standard PQC SSH "
                              "host key exists yet.", "purpose=authentication",
                              ("no standardised PQC SSH host-key algorithm",))
    if kind in {"cipher", "mac"}:
        if any(w in n for w in ("cbc", "arcfour", "3des", "md5")):
            return Classification("medium", f"{name} is weak or deprecated classically.", None, "Remove it.")
        return Classification("none", f"{name} has adequate quantum margin.", None, "Keep.")
    return Classification("unknown", f"Unclassified SSH {kind} {name}.", None, "Review.")


# ---------- priority ----------

_RISK_POINTS = {"critical": 4, "high": 3, "medium": 2, "low": 1, "none": 0, "unknown": 2}
_LEVEL = {"low": 0, "medium": 1, "high": 2}


def priority(risk: str, criticality: str = "medium", exposure: str = "external",
             data_sensitivity: str = "medium", confidence: str = "confirmed") -> str:
    """Review priority. P1-P4 are consulting priorities, not vulnerability severities."""
    if risk == "none":
        return "P4"
    if risk == "unknown":
        return "P3"
    points = _RISK_POINTS[risk] * 2 + _LEVEL.get(criticality, 1) + _LEVEL.get(data_sensitivity, 1)
    points += 1 if exposure == "external" else 0
    if confidence in {"low", "unknown", "inferred"}:
        points -= 1
    return "P1" if points >= 11 else "P2" if points >= 8 else "P3" if points >= 4 else "P4"
