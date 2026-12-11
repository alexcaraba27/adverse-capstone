"""Business logic: capture, seal, retrieve, verify, and log access.

This is where the trust decisions live. The web server only calls into it.
"""

import json
import os
from datetime import datetime, timezone

from adverse import seal, vendor


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class StoreUnavailable(Exception):
    """The record store can't be written to right now."""


class AccessDenied(Exception):
    pass


class NotAuthenticated(Exception):
    pass


class RecordNotFound(Exception):
    pass


class Adverse:
    def __init__(self, conn, signing_key, buffer_path, vendor_screen=vendor.screen, clock=utc_now):
        self.conn = conn
        self.key = signing_key
        self.public_key = seal.public_key_b64(signing_key)
        self.buffer_path = buffer_path
        self.vendor_screen = vendor_screen
        self.clock = clock
        self.store_available = True  # flipped off to simulate an outage

    # ---------- S2: automatic capture ----------

    def capture(self, request):
        """Proxy a screening request to the vendor and capture the response.

        The vendor's response always goes back to the hiring system unchanged,
        even if Adverse can't save it (R2). Saving happens after the vendor
        call and never changes what is returned.
        """
        response = self.vendor_screen(request)
        captured_at = self.clock()
        try:
            self._seal_and_store(request, response, captured_at, sealed_late=False)
        except StoreUnavailable:
            self._buffer(request, response, captured_at)
        return response

    def replay_buffer(self):
        """Seal anything captured during an outage. Returns how many were sealed."""
        if not os.path.exists(self.buffer_path):
            return 0
        with open(self.buffer_path, encoding="utf-8") as f:
            items = [json.loads(line) for line in f if line.strip()]
        sealed = 0
        remaining = []
        for item in items:
            try:
                self._seal_and_store(
                    item["request"], item["response"], item["captured_at"], sealed_late=True
                )
                sealed += 1
            except StoreUnavailable:
                remaining.append(item)
        with open(self.buffer_path, "w", encoding="utf-8") as f:
            for item in remaining:
                f.write(json.dumps(item) + "\n")
        return sealed

    def _buffer(self, request, response, captured_at):
        with open(self.buffer_path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"request": request, "response": response, "captured_at": captured_at}) + "\n")

    def _seal_and_store(self, request, response, captured_at, sealed_late):
        if not self.store_available:
            raise StoreUnavailable()
        existing = self.conn.execute(
            "SELECT id FROM decision_records WHERE vendor_response_id = ?", (response["response_id"],)
        ).fetchone()
        if existing:  # one vendor response -> exactly one record, even on replay
            return existing["id"]
        record = {
            "vendor_response_id": response["response_id"],
            "candidate_ref": response["candidate_ref"],
            "job_id": response["job_id"],
            "decision": response["decision"],
            "score": response["score"],
            "threshold": response["threshold"],
            "vendor_explanation": response["explanation"],  # stored verbatim (R5)
            "model_version": response["model_version"],
            "settings_fingerprint": response["settings_fingerprint"],
            "resume_sha256": seal.sha256_hex(request["resume_text"]),
            "captured_at": captured_at,
        }
        record["record_hash"] = seal.record_hash(record)
        record["signature"] = seal.sign(self.key, record["record_hash"])
        record["signer_public_key"] = self.public_key
        record["sealed_at"] = self.clock()
        record["sealed_late"] = 1 if sealed_late else 0
        cols = ", ".join(record)
        marks = ", ".join("?" for _ in record)
        cur = self.conn.execute(f"INSERT INTO decision_records ({cols}) VALUES ({marks})", list(record.values()))
        self.conn.commit()
        return cur.lastrowid

    # ---------- login ----------

    def user_for_token(self, token):
        if not token:
            raise NotAuthenticated()
        row = self.conn.execute("SELECT * FROM users WHERE token = ?", (token,)).fetchone()
        if row is None:
            raise NotAuthenticated()
        return dict(row)

    # ---------- S1 + S4: open a record, logging first ----------

    def can_view(self, user, record_id):
        if user["role"] == "in_house_lawyer":
            return True
        grant = self.conn.execute(
            "SELECT expires_at FROM record_access WHERE record_id = ? AND user_id = ?",
            (record_id, user["id"]),
        ).fetchone()
        if grant is None:
            return False
        return grant["expires_at"] is None or grant["expires_at"] > self.clock()

    def open_record(self, token, record_id):
        """Return a record for display. The access is logged before it's returned."""
        user = self.user_for_token(token)
        row = self._get_row(record_id)
        if not self.can_view(user, record_id):
            self._log(record_id, user, "denied")
            raise AccessDenied()
        self._log(record_id, user, "open")
        record = dict(row)
        ok, reason = seal.verify(record)
        record["verification"] = {"status": "Verified" if ok else "Failed verification", "detail": reason}
        record["sealed_late"] = bool(record["sealed_late"])
        return record

    def access_log(self, token, record_id):
        user = self.user_for_token(token)
        self._get_row(record_id)
        if not self.can_view(user, record_id):
            self._log(record_id, user, "denied")
            raise AccessDenied()
        rows = self.conn.execute(
            "SELECT user_name, user_role, action, at FROM access_log WHERE record_id = ? ORDER BY id",
            (record_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    def _get_row(self, record_id):
        row = self.conn.execute("SELECT * FROM decision_records WHERE id = ?", (record_id,)).fetchone()
        if row is None:
            raise RecordNotFound()
        return row

    def _log(self, record_id, user, action):
        self.conn.execute(
            "INSERT INTO access_log (record_id, user_id, user_name, user_role, action, at) VALUES (?, ?, ?, ?, ?, ?)",
            (record_id, user["id"], user["name"], user["role"], action, self.clock()),
        )
        self.conn.commit()

    # ---------- S3: public verification bundle ----------

    def verification_bundle(self, record_id):
        """Everything a third party needs to check a record offline. No login required."""
        record = dict(self._get_row(record_id))
        bundle = {field: record[field] for field in seal.SEALED_FIELDS}
        bundle.update(
            record_hash=record["record_hash"],
            signature=record["signature"],
            signer_public_key=record["signer_public_key"],
        )
        return bundle
