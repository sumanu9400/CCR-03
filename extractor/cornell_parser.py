from bs4 import BeautifulSoup
import re

def parse_cornell_section(html, url):
    soup = BeautifulSoup(html, 'lxml')
    
    # 1. Extract Citation and Section Number from URL or Title
    # Pattern: .../17-CCR-100000
    match = re.search(r'/(\d+)-CCR-([\w\.]+)', url)
    if match:
        title_num = match.group(1)
        section_num = match.group(2)
        citation = f"{title_num} CCR § {section_num}"
    else:
        title_num = ""
        section_num = ""
        citation = ""

    # 2. Extract Title/Heading
    # og:title often has: "Cal. Code Regs. Tit. 17, § 100000 - Conflict of Interest Code - CIRM"
    og_title = soup.find("meta", property="og:title")
    full_heading = og_title["content"] if og_title else ""
    
    section_heading = ""
    if " - " in full_heading:
        section_heading = full_heading.split(" - ", 1)[1]

    # 3. Extract Breadcrumbs
    # Cornell breadcrumbs are usually in a <nav> or a <ul> with class "breadcrumb"
    breadcrumb_list = []
    bc_container = soup.find("ul", class_="breadcrumb") or soup.find("div", class_="breadcrumb")
    if bc_container:
        breadcrumb_list = [li.get_text().strip() for li in bc_container.find_all("li")]
    
    if not breadcrumb_list:
        # Fallback to manual breadcrumb extraction from title/meta
        breadcrumb_list = ["California Code of Regulations", f"Title {title_num}"]

    # 4. Extract Content
    # On Cornell, the actual regulation text is often in the main region
    # We look for the "Notes" section and everything before it in the main content area
    content_text = ""
    main_content = soup.find("main") or soup.find("div", id="content") or soup.find("article")
    
    if main_content:
        # Remove navigation, ads, etc.
        for noise in main_content.find_all(["nav", "footer", "script", "style"]):
            noise.decompose()
        
        # Cornell specific: content is often in the first few paragraphs or a specific div
        # For CCR, it's often unstructured text.
        content_text = main_content.get_text(separator="\n", strip=True)
        
        # Clean up: remove breadcrumbs and title from the start of content
        if section_heading in content_text:
            content_text = content_text.split(section_heading, 1)[-1].strip()

    return {
        "section_number": section_num,
        "section_heading": section_heading,
        "citation": citation,
        "breadcrumb_path": " > ".join(breadcrumb_list),
        "content_markdown": content_text,
        "title_number": title_num
    }
