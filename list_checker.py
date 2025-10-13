import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin


BASE_LOCAL = "http://localhost:8000/Bingo-Nooords-Brawlers-Season-1/pages/objectives/"

def get_soup(rel_url):
    url = urljoin(BASE_LOCAL, rel_url)
    response = requests.get(url)
    response.raise_for_status()

    return BeautifulSoup(response.text, "html.parser")

def has_orphan_li(rel_url):
    soup = get_soup(rel_url)

    for il in soup.find_all("li"):
        parent = il.find_parent(["ul", "ol"])
        if parent is None:
            return True
        
    return False




def has_nested_ul(rel_url):
    soup = get_soup(rel_url)

    # Find all <ul> elements
    for ul in soup.find_all("ul"):
        # Check if this <ul> directly contains another <ul>
        nested = ul.find("ul", recursive=False)
        if nested:
            print(f"Found nested <ul> inside another <ul> at line {nested.sourceline if hasattr(nested, 'sourceline') else 'unknown'}")
            return True

    return False

def check_all(pages):
    result = []
    for page in pages:
        if (has_orphan_li(page)):
            result.append(page)

    return result


def save_as_txt(data, filename="bad-sites.txt"):
    with open(filename, "w", encoding="utf-8") as f:
        f.writelines(data)
    print("Saved to", filename)


if __name__ == "__main__":
    with open("objective-endpoints.txt") as f:
        lines = f.readlines()

        all_data = check_all(lines)
        save_as_txt(all_data)
