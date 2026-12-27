
import os
import requests

from pathlib import Path
from dotenv import load_dotenv
from requests.auth import HTTPBasicAuth


# =====================================================
# 1. CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

CONFLUENCE_URL = os.getenv("CONFLUENCE_URL", "").rstrip("/")
EMAIL = os.getenv("CONFLUENCE_EMAIL")
API_TOKEN = os.getenv("CONFLUENCE_API_TOKEN")

if not all([CONFLUENCE_URL, EMAIL, API_TOKEN]):
    raise ValueError("Missing Confluence environment variables in .env")

BASE_API_URL = f"{CONFLUENCE_URL}/wiki/api/v2"

session = requests.Session()
session.auth = HTTPBasicAuth(EMAIL, API_TOKEN)
session.headers.update({
    "Accept": "application/json"
})


# =====================================================
# 2. GENERIC API REQUEST
# =====================================================

def api_get(endpoint, params=None):

    url = f"{BASE_API_URL}{endpoint}"

    response = session.get(
        url,
        params=params,
        timeout=30
    )

    print(f"\nHTTP Status: {response.status_code}")

    response.raise_for_status()

    return response.json()


# =====================================================
# 3. LIST SPACES
# GET /wiki/api/v2/spaces
# =====================================================

def list_spaces():

    print("\n========== CONFLUENCE SPACES ==========")

    data = api_get("/spaces", params={"limit": 100})

    for space in data.get("results", []):
        print(f"\nName: {space['name']}")
        print(f"Key: {space['key']}")
        print(f"ID: {space['id']}")

    return data


# =====================================================
# 4. GET SPACE DETAILS
# GET /wiki/api/v2/spaces/{id}
# =====================================================

def get_space(space_id):

    print("\n========== SPACE DETAILS ==========")

    data = api_get(f"/spaces/{space_id}")

    print(f"Name: {data.get('name')}")
    print(f"Key: {data.get('key')}")
    print(f"ID: {data.get('id')}")

    return data


# =====================================================
# 5. LIST PAGES IN A SPACE
# GET /wiki/api/v2/spaces/{id}/pages
# =====================================================

def list_pages(space_id):

    print("\n========== SPACE PAGES ==========")

    data = api_get(
        f"/spaces/{space_id}/pages",
        params={"limit": 100}
    )

    for page in data.get("results", []):
        print(f"\nTitle: {page['title']}")
        print(f"Page ID: {page['id']}")
        print(f"Status: {page.get('status')}")

    return data


# =====================================================
# 6. GET PAGE CONTENT
# GET /wiki/api/v2/pages/{id}
# =====================================================

def get_page(page_id):

    print("\n========== PAGE CONTENT ==========")

    data = api_get(
        f"/pages/{page_id}",
        params={"body-format": "storage"}
    )

    print(f"\nTitle: {data.get('title')}")
    print(f"Page ID: {data.get('id')}")

    body = data.get("body", {})
    storage = body.get("storage", {})
    content = storage.get("value", "")

    print("\nContent:")
    print(content)

    return data


# =====================================================
# 7. SEARCH CONTENT
# GET /wiki/api/v2/search
# =====================================================

def search_content(query):

    print("\n========== SEARCH RESULTS ==========")

    data = api_get(
        "/search",
        params={
            "cql": f'text ~ "{query}"',
            "limit": 100
        }
    )

    for result in data.get("results", []):
        print(f"\nTitle: {result.get('title')}")
        print(f"ID: {result.get('id')}")
        print(f"URL: {result.get('url')}")

    return data


# =====================================================
# 8. INTERACTIVE MENU
# =====================================================

def main():

    while True:

        print("\n\n===================================")
        print("       CONFLUENCE REST API")
        print("===================================")

        print("1. List all spaces")
        print("2. Get space details")
        print("3. List pages in a space")
        print("4. Get page content")
        print("5. Search Confluence")
        print("0. Exit")

        choice = input("\nChoose an operation: ")

        try:

            if choice == "1":
                list_spaces()

            elif choice == "2":
                space_id = input("Enter Space ID: ")
                get_space(space_id)

            elif choice == "3":
                space_id = input("Enter Space ID: ")
                list_pages(space_id)

            elif choice == "4":
                page_id = input("Enter Page ID: ")
                get_page(page_id)

            elif choice == "5":
                query = input("Enter search query: ")
                search_content(query)

            elif choice == "0":
                print("Goodbye!")
                break

            else:
                print("Invalid choice!")

        except requests.exceptions.HTTPError as error:
            print(f"API Error: {error}")
            if error.response is not None:
                print(error.response.text)

        except requests.exceptions.RequestException as error:
            print(f"Connection Error: {error}")

        except Exception as error:
            print(f"Error: {error}")


if __name__ == "__main__":
    main()
