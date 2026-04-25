import requests
from bs4 import BeautifulSoup

url = "https://www.law.cornell.edu/regulations/california"
headers = {"User-Agent": "Mozilla/5.0"}
resp = requests.get(url, headers=headers)
print(f"Status: {resp.status_code}")
soup = BeautifulSoup(resp.text, "lxml")
links = [a["href"] for a in soup.find_all("a", href=True) if "/regulations/california" in a["href"]]
print(f"Found {len(links)} links")
for l in links[:5]:
    print(l)
