import json

# 1. Python dict -> JSON string (dumps) and back (loads)
student = {
    "name": "Abinaya",
    "role": "AI Intern",
    "skills": ["Python", "Git", "JSON"],
    "active": True,
}

json_text = json.dumps(student, indent=2)
print("JSON String:\n", json_text)

parsed_back = json.loads(json_text)
print("Parsed name:", parsed_back["name"])
print("Type after loads:", type(parsed_back))

# 2. Write to a JSON file (dump) with UTF-8 encoding
with open("sample.json", "w", encoding="utf-8") as f:
    json.dump(student, f, indent=2, ensure_ascii=False)

# 3. Read from the JSON file (load)
with open("sample.json", "r", encoding="utf-8") as f:
    loaded_data = json.load(f)

print("Loaded from file:", loaded_data)