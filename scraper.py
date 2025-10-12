import time
import requests
from bs4 import BeautifulSoup
import json
import os
from urllib.parse import urljoin

BASE = "https://larslerdalen.github.io/Bingo-Nooords-Brawlers-Season-1/pages/objectives/"
BASE_LOCAL = "http://localhost:8000/Bingo-Nooords-Brawlers-Season-1/pages/objectives/"

def html_string(element):
    return "".join(str(c) for c in element.contents)

def parse_list(ul_or_ol):
    items = []
    for li in ul_or_ol.find_all("li", recursive=False):
        text_parts = []
        children = []

        for elem in li.contents:
            if getattr(elem, "name", None) in ("ul", "ol"):
                # Found a nested list → recurse
                nested = parse_list(elem)
                if text_parts:
                    # There was text before the nested list
                    items.append({
                        "text": "".join(text_parts).strip(),
                        "children": nested
                    })
                    text_parts = []
                else:
                    # Purely nested list (no text before)
                    items.append({"children": nested})
            else:
                # Regular content (keep inline tags intact)
                text_parts.append(str(elem))

        # Text-only list item (no nested list)
        if text_parts:
            items.append({"text": "".join(text_parts).strip()})

    return items


def get_child_content(children):
    types = []
    contents = []

    for child in children:
        if child.name is None:
            continue
        tag = child.name.lower()
        if tag in ("h3"):
            types.append("headline")
            contents.append(child.get_text(strip=True))
        elif tag == "p":
            types.append("paragraph")
            contents.append(html_string(child))
        elif tag in ("ul", "ol"):
            types.append("list")
            parsed_list = parse_list(child)
            contents.append(parsed_list)
            # types.append("list")
            # items = [li.get_text(strip=True) for li in child.find_all("li")]
            # contents.append(items)
        elif tag == "img":
            types.append("image")
            src = child.get("src")
            # make absolute
            # src = urljoin(url, src)
            contents.append(src)
        elif tag == "section" and "button-group" in child.get("class", []):
            buttons = child.find_all("a")
            for button in buttons:
                types.append("link")
                contents.append({
                    "href": button.get('href'),
                    "text": button.get_text(strip=True)
                })
        elif tag == "section":
            subType, subContent = get_child_content(child.children)
            types.append(subType)
            contents.append(subContent)
        elif tag == "span" and "image" in child.get("class", []):
            # image inside span.image
            img = child.find("img")
            if img:
                types.append("image")
                src = img.get("src")
                # src = urljoin(url, src)
                contents.append(src)
        else:
            # you can optionally ignore or treat other tags as paragraphs
            # e.g. div, section, etc.
            # For now, skip others
            pass
    
    return (types, contents)
    

def scrape_page(rel_url, id):
    url = urljoin(BASE_LOCAL, rel_url)
    print("Fetching:", url)
    resp = requests.get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")

    title_el = soup.find(["h1","h2"])
    name = title_el.get_text(strip=True) if title_el else rel_url

    container = soup.find("article") or soup.body
    types, contents = get_child_content(container.children)

    sidebar_1_html = soup.find(id="sidebar1")
    sidebar1 = {}
    if sidebar_1_html:
        sidebar_1_types, sidebar_1_content = get_child_content(sidebar_1_html.children)
        sidebar1 = {
            "type": sidebar_1_types,
            "content": sidebar_1_content
        }

    sidebar_2_html = soup.find(id="sidebar2")
    sidebar2 = {}
    if sidebar_2_html:
        sidebar_2_types, sidebar_2_content = get_child_content(sidebar_2_html.children)
        sidebar2 = {
            "type": sidebar_2_types,
            "content": sidebar_2_content
        }

    # print("DEBUG length:", len(resp.text))
    # print("DEBUG snippet:", resp.text[:500])  # first 500 chars
    # print("Sidebar1 found?", bool(soup.find(id="sidebar1")))
    # print("Sidebar2 found?", bool(soup.find(id="sidebar2")))
    difficulty = "medium"
    tags = []
    
    return {
        "id": id, 
        "name": name,
        "type": types,
        "content": contents,
        "sidebar1": sidebar1,
        "sidebar2": sidebar2,
        "tags": tags,
        "difficulty": difficulty,
        "path": rel_url
    }

def scrape_all(relative_urls):
    results = []
    id = 0
    for rel in relative_urls:
        try:
            entry = scrape_page(rel, id)
            results.append(entry)
            id+=1
            time.sleep(1)
        except Exception as e:
            print("Error on", rel, e)
    # assign IDs (for example, sequential)
    for idx, ent in enumerate(results, start=1):
        ent["id"] = idx
    return results


def save_as_json(data, filename="bingo_objectives2.json"):
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print("Saved to", filename)


if __name__ == "__main__":
    with open("objective-endpoints.txt") as f:
        lines = f.readlines()

        all_data = scrape_all(["kill/kill_bosses_liurnia.html"])
        save_as_json(all_data)
