"""Turn a raw TLS scan into findings in the unified evidence model.

Certificate keys, the negotiated key exchange, the hybrid-PQC probe, handshake signatures
and symmetric ciphers each become separate findings. An RSA certificate never implies RSA
key exchange, and a negotiated value is never inferred from an advertised one.
"""

from __future__ import annotations

from .. import SCANNER_VERSION, pqc
from ..evidence import make_finding
from .tls import TLSScanResult


def normalize(scan: TLSScanResult, asset: dict | None = None) -> list[dict]:
    asset = asset or {}
    net = {"fqdn": scan.hostname, "ip": scan.ip, "port": scan.port, "protocol": "tls"}
    base = dict(asset=asset, source_type="network", scanner_name="hawcrypt-tls",
                scanner_version=SCANNER_VERSION, network_location=net)
    out: list[dict] = []

    for version, supported in scan.protocols.items():
        if supported:
            out.append(make_finding(
                **base, category="protocol", component="protocol", observation=f"Endpoint accepts {version}",
                algorithm=version, purpose="protocol", observation_type="observed",
                cls=pqc.classify_protocol(version), confidence="confirmed",
                rationale=f"A {version}-only handshake completed.", method="tls-handshake",
                rule_id="QR-TLS-PROTOCOL"))

    kex = scan.key_exchange
    if kex and not kex.get("group"):
        # TLS 1.3 without a reported group: the key exchange is unknown, never assumed to be ECDHE.
        out.append(make_finding(
            **base, category="key-exchange", component="key-establishment",
            observation="Key-exchange group of the default handshake was not observed", algorithm="unknown",
            purpose="key_establishment", observation_type="unknown",
            cls=pqc.probe_not_checked("The negotiated key-exchange group",
                                      "TLS 1.3 cipher suites do not name the group and no tool reported it"),
            confidence="unknown", rationale=kex.get("source", ""), method="tls-handshake",
            rule_id="QR-TLS-KEX", params={"source": kex.get("source")}))
    elif kex:
        group = kex["group"]
        negotiated = kex["confidence"] == "confirmed"
        out.append(make_finding(
            **base, category="key-exchange", component="key-establishment",
            observation=f"Default handshake {'negotiated' if negotiated else 'appears to use'} {group}",
            algorithm=group, purpose="key_establishment",
            observation_type="negotiated" if negotiated else "unknown",
            cls=pqc.classify_key_exchange(group),
            confidence="confirmed" if negotiated else "low",
            rationale=(f"Group reported by {kex.get('source')} for a default client offer." if negotiated else
                       f"Inferred from the TLS 1.2 {kex.get('source')}; the exact group was not observed."),
            method="openssl s_client" if negotiated else "cipher-suite inference",
            rule_id="QR-TLS-KEX", params={"source": kex.get("source")}))

    # The hybrid probe is its own fact: what happens under a PQC-only offer. Only a completed
    # handshake that the server refused is reported as unsupported; anything else is unknown.
    outcome = getattr(scan, "pqc_hybrid", "not_tested")
    if outcome == "not_tested" and scan.pqc_hybrid_supported is not None:
        outcome = "supported" if scan.pqc_hybrid_supported else "unsupported"
    reason = getattr(scan, "pqc_hybrid_reason", None)
    if outcome in {"not_tested", "unknown", "error"}:
        out.append(make_finding(
            **base, category="pqc-probe", component="key-establishment",
            observation="Hybrid ML-KEM support not determined" if outcome != "not_tested"
            else "Hybrid ML-KEM support not checked", algorithm="X25519MLKEM768",
            purpose="key_establishment", observation_type="unknown",
            cls=pqc.probe_not_checked("Hybrid X25519MLKEM768 support",
                                      reason or "no OpenSSL 3.5+ binary was available to the scanner"),
            confidence="unknown", rationale=f"Probe outcome: {outcome}" + (f" ({reason})" if reason else ""),
            method="openssl s_client -groups", rule_id="QR-TLS-PQC-PROBE",
            params={"probe_outcome": outcome}))
    elif outcome == "supported":
        out.append(make_finding(
            **base, category="pqc-probe", component="key-establishment",
            observation="Accepts hybrid X25519MLKEM768 when it is the only group offered",
            algorithm="X25519MLKEM768", purpose="key_establishment", observation_type="negotiated",
            cls=pqc.classify_key_exchange("X25519MLKEM768"), confidence="confirmed",
            rationale="A TLS 1.3 handshake offering only X25519MLKEM768 completed.",
            method="openssl s_client -groups", rule_id="QR-TLS-PQC-PROBE",
            params={"offer": "X25519MLKEM768 only", "probe_outcome": outcome}))
    else:
        out.append(make_finding(
            **base, category="pqc-probe", component="key-establishment",
            observation="Did not accept hybrid X25519MLKEM768 when it was the only group offered",
            algorithm="X25519MLKEM768", purpose="key_establishment", observation_type="observed",
            cls=pqc.Classification(
                "medium", "The endpoint refused HawCrypt's hybrid-only offer. Other PQC groups and "
                "client configurations were not tested, so this is not proof that no PQC support exists.",
                None, "Ask the platform owner when X25519MLKEM768 will be enabled."),
            confidence="high", rationale="The server answered a TLS 1.3 offer of only X25519MLKEM768 with a refusal.",
            method="openssl s_client -groups", rule_id="QR-TLS-PQC-PROBE",
            params={"offer": "X25519MLKEM768 only", "assertion": "absent", "probe_outcome": "unsupported"}))

    for suite in scan.cipher_suites:
        enumerated = "sslscan" in scan.tools
        out.append(make_finding(
            **base, category="cipher-suite", component="symmetric-encryption",
            observation=f"Cipher suite {suite} {'accepted when offered' if enumerated else 'negotiated'}",
            algorithm=suite, purpose="encryption",
            observation_type="advertised" if enumerated else "negotiated",
            cls=pqc.classify_cipher(suite), confidence="confirmed",
            rationale="Enumerated by SSLScan." if enumerated else "Selected in a completed handshake.",
            method="sslscan" if enumerated else "tls-handshake", rule_id="QR-TLS-CIPHER"))

    for cert in scan.certificates:
        role = "leaf" if cert.position == 0 else ("root" if cert.self_signed else "intermediate")
        params = {"key_size": cert.key_size, "curve": cert.curve, "role": role, "subject": cert.subject,
                  "issuer": cert.issuer, "not_after": cert.not_after, "days_remaining": cert.days_remaining,
                  "sha256": cert.sha256, "signature_algorithm": cert.signature_algorithm}
        common = dict(**base, params=params, confidence="confirmed", method="x509-parse",
                      observation_type="observed", rationale="Parsed from the certificate the server presented.")
        out.append(make_finding(
            **common, category="certificate", component="certificate-public-key",
            observation=f"{role.title()} certificate {cert.subject} uses {cert.key_algorithm}"
                        f"{'-' + str(cert.key_size) if cert.key_size else ''}",
            algorithm=cert.key_algorithm, purpose="certificate",
            cls=pqc.classify_public_key(cert.key_algorithm, cert.key_size), rule_id="QR-X509-KEY"))
        weak = pqc.classify_signature_hash(cert.signature_algorithm)
        if weak:
            out.append(make_finding(
                **common, category="signature", component="certificate-signature",
                observation=f"{role.title()} certificate signed with {cert.signature_algorithm}",
                algorithm=cert.signature_algorithm, purpose="signature", cls=weak, rule_id="QR-X509-SIGHASH"))

    if scan.peer_signature:
        sig = scan.peer_signature
        alg = "RSA" if "rsa" in sig.lower() else "EC" if "ecdsa" in sig.lower() else sig
        out.append(make_finding(
            **base, category="signature", component="handshake-signature",
            observation=f"Server handshake signature {sig}", algorithm=sig, purpose="authentication",
            observation_type="negotiated", cls=pqc.classify_public_key(alg, None, "handshake signature"),
            confidence="confirmed", rationale="Signature scheme reported by openssl s_client.",
            method="openssl s_client", rule_id="QR-TLS-SIGALG"))
    return out
