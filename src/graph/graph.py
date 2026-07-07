import os
import requests
from typing import Any, Dict, Iterator, Optional

from src.helper.register import get_required_config_value

class GraphClient:
    """
    Simple Microsoft Graph client.

    Required environment variables:
      GRAPH_TENANT_ID
      GRAPH_CLIENT_ID
      GRAPH_CLIENT_SECRET


    Example:
      SHAREPOINT_HOSTNAME=mdigital.sharepoint.com
      SHAREPOINT_SITE_PATH=/sites/PSPWorkflow
    """

    GRAPH_BASE_URL = "https://graph.microsoft.com/v1.0"
    LOGIN_BASE_URL = "https://login.microsoftonline.com"

    def __init__(self):
        self.tenant_id = get_required_config_value("TENANT_ID")
        self.client_id = get_required_config_value("CLIENT_ID")
        self.client_secret = get_required_config_value("CLIENT_SECRET")

        self.session = requests.Session()
        self.access_token: Optional[str] = None

    def __del__(self):
        """
        Destructor: close the requests session when the object is destroyed.
        """
        try:
            self.close()
        except Exception:
            pass

    def close(self):
        """
        Explicitly close the HTTP session.
        """
        if self.session:
            self.session.close()

    def get_access_token(self) -> str:
        """
        Get an application access token using client credentials.
        """
        url = f"{self.LOGIN_BASE_URL}/{self.tenant_id}/oauth2/v2.0/token"

        data = {
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "scope": "https://graph.microsoft.com/.default",
            "grant_type": "client_credentials",
        }

        response = self.session.post(url, data=data)

        if not response.ok:
            print("Token request failed")
            print("Status:", response.status_code)
            print("Response:", response.text)

        response.raise_for_status()

        self.access_token = response.json()["access_token"]
        return self.access_token
