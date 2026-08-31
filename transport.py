"""HTTP to the miner, with authentication where the board requires it.

AxeOS serves its API to anyone who asks. Stay Open gates every endpoint behind a
bearer token, because the vendor firmware it replaces shipped with no
authentication at all and anyone on the network could retune or repoint the
miner.

That token has a second consequence worth knowing about. The firmware keeps
eight sessions and evicts the least recently used, so a client that logs in per
request will quietly push a browser tab or another tool off the device. This
module logs in once, reuses the token, and only re-authenticates when a request
comes back 401 -- which also handles the token being invalidated by a restart,
and a benchmark restarts the miner for every combination it tests.
"""
import requests


class Miner:
    def __init__(self, base_url, password=None, timeout=10):
        self.base = base_url.rstrip("/")
        self.password = password
        self.timeout = timeout
        self._token = None

    # ---- authentication ----

    def _login(self):
        """Obtain a session token. Returns True if authenticated or if the
        device needs no authentication at all."""
        if not self.password:
            return False
        try:
            r = requests.post("%s/api/system/login" % self.base,
                              json={"password": self.password},
                              timeout=self.timeout)
            r.raise_for_status()
            self._token = r.json().get("token")
            return bool(self._token)
        except requests.exceptions.RequestException:
            self._token = None
            return False

    def _headers(self):
        return {"Authorization": "Bearer " + self._token} if self._token else {}

    # ---- requests ----

    def _send(self, method, path, **kw):
        """One request, retried once after re-authenticating on a 401.

        A restart invalidates sessions, and this tool restarts the miner between
        combinations, so a 401 in the middle of a run is expected rather than
        exceptional. Treating it as a hard failure would end a benchmark that
        has nothing wrong with it.
        """
        url = "%s%s" % (self.base, path)
        kw.setdefault("timeout", self.timeout)
        for attempt in (1, 2):
            r = requests.request(method, url, headers=self._headers(), **kw)
            if r.status_code == 401 and attempt == 1 and self.password:
                if self._login():
                    continue
            r.raise_for_status()
            return r
        r.raise_for_status()
        return r

    def get_json(self, path):
        return self._send("GET", path).json()

    def patch_json(self, path, payload):
        return self._send("PATCH", path, json=payload)

    def post(self, path):
        return self._send("POST", path)

    # ---- probing ----

    def probe(self):
        """Reach /api/system/info, authenticating first if a password was given.

        Returns (info, needs_password). needs_password is True when the device
        answered 401 and no working password is held -- the one failure a caller
        should report as a missing credential rather than as an unreachable
        miner.
        """
        if self.password and not self._token:
            self._login()
        try:
            return self.get_json("/api/system/info"), False
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code == 401:
                return None, True
            return None, False
        except requests.exceptions.RequestException:
            # Unreachable, refused, timed out, DNS -- all the same to a caller
            # deciding whether to start. Reported as "could not reach", not as a
            # traceback: a wrong IP is the most likely reason anyone sees this.
            return None, False
