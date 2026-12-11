"""Authentication without keys in the repo.

- BigQuery: Application Default Credentials (`gcloud auth application-default login`).
- YouTube Data + Analytics: OAuth desktop flow with a client file kept next to the repo
  (client_secret.json, git-ignored). The token is cached in token.json (git-ignored).
- Headless (Railway cron): YT_CLIENT_ID, YT_CLIENT_SECRET and YT_REFRESH_TOKEN env vars,
  set by the owner in the Railway dashboard. Nothing is written to disk.
"""
import os
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from .config import ROOT

SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def youtube_credentials(client_file: Path = ROOT / "client_secret.json",
                        token_file: Path = ROOT / "token.json") -> Credentials:
    if os.environ.get("YT_REFRESH_TOKEN"):
        creds = Credentials(
            token=None,
            refresh_token=os.environ["YT_REFRESH_TOKEN"],
            token_uri="https://oauth2.googleapis.com/token",
            client_id=os.environ["YT_CLIENT_ID"],
            client_secret=os.environ["YT_CLIENT_SECRET"],
            scopes=SCOPES,
        )
        creds.refresh(Request())
        return creds
    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not client_file.exists():
            raise SystemExit(f"OAuth client file not found: {client_file}. See README, step 3.")
        flow = InstalledAppFlow.from_client_secrets_file(str(client_file), SCOPES)
        creds = flow.run_local_server(port=0)
    token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds


# Receita (Lacuna Divergente, 11/12/2026). Token SEPARADO para nao quebrar o token
# atual (local e Railway): pedir um escopo novo num refresh token antigo da invalid_scope.
MONETARY_SCOPES = SCOPES + [
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
]


def revenue_credentials(client_file: Path = ROOT / "client_secret.json",
                        token_file: Path = ROOT / "token_monetary.json") -> Credentials:
    """Credenciais com o escopo monetario. A 1a vez abre o navegador (o dono autoriza
    com a conta DONA do canal); depois renova sozinho pelo token_monetary.json."""
    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), MONETARY_SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    else:
        if not client_file.exists():
            raise SystemExit(f"OAuth client file not found: {client_file}.")
        flow = InstalledAppFlow.from_client_secrets_file(str(client_file), MONETARY_SCOPES)
        creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    token_file.write_text(creds.to_json(), encoding="utf-8")
    return creds
