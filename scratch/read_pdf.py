from pypdf import PdfReader

reader = PdfReader("Intership Assignment.pdf")
text = ""
for page in reader.pages:
    text += page.extract_text() + "\n"

with open("assignment_text.txt", "w", encoding="utf-8") as f:
    f.write(text)

print("PDF text extracted to assignment_text.txt")
