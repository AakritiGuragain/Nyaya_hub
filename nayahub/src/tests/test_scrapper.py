import requests
from bs4 import BeautifulSoup

def test_court_connection():
    # URL targeting the Case Management Selector portal
    url = "https://supremecourt.gov.np/special/syspublic.php?d=reports&f=courtselect"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    print(f"Connecting to: {url}...")
    
    try:
        response = requests.get(url, headers=headers, timeout=15)
        
        if response.status_code == 200:
            print("Successfully reached the Supreme Court Portal!")
            
            # Initialize BeautifulSoup to parse text
            soup = BeautifulSoup(response.content, "html.parser")
            
            # Print page title to verify parsing works
            page_title = soup.title.string if soup.title else "No Title Found"
            print(f"Page Title Found: {page_title}")
            
            # Short preview of raw text content to confirm it's readable
            print("\nPreview of readable content on the page:")
            print(soup.get_text()[:300].strip())
            
        else:
            print(f"Failed to fetch page. Status Code: {response.status_code}")
            
    except requests.exceptions.Timeout:
        print("Error: Connection timed out. The Supreme Court server might be down or slow right now.")
    except Exception as e:
        print(f"An unexpected error occurred: {e}")

if __name__ == "__main__":
    test_court_connection()