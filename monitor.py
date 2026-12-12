
import requests
import time
from urllib.parse import urlparse


def check_website(url):

    url = url.strip()

    if not url.startswith(("http://", "https://")):
        url = "https://" + url

    parsed_url = urlparse(url)

    if (
        parsed_url.scheme not in ("http", "https")
        or not parsed_url.hostname
        or any(char.isspace() for char in parsed_url.netloc)
    ):
        return {
            "Website": url,
            "Status": "Invalid URL",
            "HTTP Code": "N/A",
            "Response Time": None,
            "Message": "Invalid website URL."
        }

    try:

        start_time = time.perf_counter()

        response = requests.get(
            url,
            timeout=10,
            allow_redirects=True,
            headers={
                "User-Agent": "WebsiteMonitor/1.0"
            }
        )

        end_time = time.perf_counter()

        response_time = (
            end_time - start_time
        ) * 1000

        code = response.status_code

        if 200 <= code < 400:
            status = "Online"

        elif 400 <= code < 500:
            status = "Client Error"

        else:
            status = "Server Error"

        return {
            "Website": url,
            "Status": status,
            "HTTP Code": code,
            "Response Time": round(response_time, 2),
            "Message": response.reason
        }

    except requests.exceptions.Timeout:

        return {
            "Website": url,
            "Status": "Offline",
            "HTTP Code": "N/A",
            "Response Time": None,
            "Message": "Request timed out."
        }

    except requests.exceptions.ConnectionError:

        return {
            "Website": url,
            "Status": "Offline",
            "HTTP Code": "N/A",
            "Response Time": None,
            "Message": "Connection failed."
        }

    except requests.exceptions.RequestException as e:

        return {
            "Website": url,
            "Status": "Error",
            "HTTP Code": "N/A",
            "Response Time": None,
            "Message": str(e)
        }
