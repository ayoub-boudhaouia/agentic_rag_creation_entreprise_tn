"""Appels HTTP avec nouvelle tentative automatique en cas de limite de requetes (429) ou d'indisponibilite (500/503)."""
import time

import requests


def post_with_retry(url, retries=2, post=None, **kw):
    """POST avec attente croissante (2 s puis 4 s) avant de retenter. Renvoie la derniere reponse."""
    post = post or requests.post
    for tentative in range(retries + 1):
        r = post(url, **kw)
        if getattr(r, "status_code", 200) in (429, 500, 503) and tentative < retries:
            time.sleep(2 * (tentative + 1))
            continue
        return r
