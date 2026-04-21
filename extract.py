import base64
import json
import os
import pandas as pd
from openai import OpenAI

# connect to OpenAI: reads the API key from the environment variable
client = OpenAI()

# create the output folder if it doesn't exist yet
os.makedirs("output", exist_ok=True)


#  opens an image file and converts it to a base64 string
def encode_image(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


#  sends an image + a text prompt to GPT-4.1 and returns a Python list of courses

def ask_gpt(image_path, prompt):
    # encode the image as base64 so we can send it through the API
    image_data = encode_image(image_path)

    # send the image and prompt to GPT-4.1
    response = client.responses.create(
        model="gpt-4.1",
        input=[{
            "role": "user",
            "content": [
                {"type": "input_text", "text": prompt},
                # the data URL format tells the API this is a base64 encoded PNG image
                {"type": "input_image", "image_url": f"data:image/png;base64,{image_data}"}
            ]
        }]
    )

    # get the raw text response from GPT
    text = response.output_text.strip()


    #parse the JSON cleanly
    if text.startswith("```"):
        text = text.split("\n", 1)[1]       # remove the first line (```json)
        text = text.rsplit("```", 1)[0]     # remove the closing ```

    # convert the JSON string into a Python list of dictionaries
    # each dictionary represents one course row
    courses = json.loads(text)
    print(f"  Got {len(courses)} courses")
    return courses



# MATHEMATICS
# extract math courses from page 1 of the PDF

print("Extracting Mathematics:")
math_courses = ask_gpt("page1.png", """
Extract the Mathematics courses from this flowchart.
Return a JSON array only. No explanation.
Each object needs: "Course Code", "Course Title", "Course Credits" (integer),
"Prerequisites" (string or "NONE"), "Category" (always "Mathematics").
""")
# convert the list of dictionaries into a pandas DataFrame
# save it as an Excel file
df = pd.DataFrame(math_courses)
df.to_excel("output/Mathematics.xlsx", index=False)  # index=False avoids adding row numbers as a column
print("  Saved Mathematics.xlsx")



# COMPUTER SCIENCE

# only Required and Computing Elective(specialization coursrs in page2)
print("Extracting Computer Science:" "")

cs_courses = ask_gpt("page1.png", """
Extract ALL Computer Science core courses from this flowchart (Area 2).
Include every CSC course visible: CSC 1401, CSC 2302, CSC 2305, CSC 2306,
CSC 3315, CSC 3323, CSC 3324, CSC 3326, CSC 3351, CSC 3371, CSC 3374,
and the Computing Elective (CSC 33xx/43xx).
Return a JSON array only. No explanation.
Each object needs:
"Course Code": exact code as shown,
"Course Title": full course name,
"Course Credits": integer,
"Prerequisites": list ALL prerequisites AND corequisites exactly as shown 
by the arrows in the flowchart, comma separated. Do not simplify or pick just one. 
If none put "NONE",
"Category": "Required" for core courses, "Computing elective" for CSC 33xx/43xx.
""")
df = pd.DataFrame(cs_courses)
df.to_excel("output/ComputerScience.xlsx", index=False)
print("  Saved ComputerScience.xlsx")



# SCIENCE & ENGINEERING
# extract PHY, BIO, CHE, and EGR courses

print("Extracting Science & Engineering:")
se_courses = ask_gpt("page1.png", """
Extract the Science and Engineering courses from this flowchart (Area 1b).
Include PHY, BIO, CHE courses AND all EGR courses including 
EGR 2302 Engineering Economics, EGR 4300 Internship, EGR 4402 Capstone Design.
Return a JSON array only. No explanation.
Each object needs:
"Course Code": exact code as shown,
"Course Title": full course name,
"Course Credits": integer (EGR 4300 is 3 SCH, EGR 4402 is 4 SCH),
"Prerequisites" (string or "NONE"),
"Category": "Science" for PHY/BIO/CHE, "Engineering" for EGR.
""")
df = pd.DataFrame(se_courses)
df.to_excel("output/ScienceEngineering.xlsx", index=False)
print("  Saved ScienceEngineering.xlsx")



# GENED
# extract gen ed courses
# each block of courses gets its own category like GenEd_Arabic, GenEd_Humanities etc.

print("Extracting GenEd:")
gened_courses = ask_gpt("page1.png", """
Extract ALL General Education courses from this flowchart (Area 4).
Include FYE, FAS, ENG, COM, ARA/ARB, HUM, LIT, PHI, ART, HIS, PSC,
ECO, GEO, PSY, SOC, SSC, SLP, FRN courses.
For blocks with multiple options, make one row per course.
Return a JSON array only. No explanation.
Each object needs:
"Course Code": clean course code only like "FRN 3210" or "ARA 1201". 
No descriptive text in the code field,
"Course Title": full course name,
"Course Credits": integer,
"Prerequisites": string or "NONE",
"Category": use "GenEd" for standalone courses like FYE, FAS, ENG, COM.
Use "GenEd_Arabic" for ARA/ARB/FRN courses,
"GenEd_Humanities" for HUM/LIT/PHI courses,
"GenEd_ArtAppreciation" for ART courses,
"GenEd_HistoryPoliticalScience" for HIS/PSC courses,
"GenEd_SocialSciences" for ECO/GEO/PSY/SOC/SSC courses,
"GenEd_CivicEngagement" for SLP/civic engagement courses.
""")
df = pd.DataFrame(gened_courses)
df.to_excel("output/GenEd.xlsx", index=False)
print("  Saved GenEd.xlsx")


# SPECIALIZATIONS
# one API call per specialization, each in an excel file

# dictionary mapping short name to full name
# short name is used for the filename, full name goes into the prompt
spec_names = {
    "AI": "Artificial Intelligence (AI)",
    "ACS": "Advanced Computer Science (ACS)",
    "BDA": "Big Data Analytics (BDA)",
    "CSys": "Computer Systems (CSys)",
    "SE": "Software Engineering (SE)"
}

for short, full in spec_names.items():
    print(f"Extracting {full}...")
    courses = ask_gpt("page2.png", f"""
Extract ONLY the {full} specialization courses from this image.
Return a JSON array only. No explanation.
Each object needs: "Course Code", "Course Title", "Course Credits" (integer, always 3),
"Prerequisites" (exactly as shown in the table, comma separated if multiple),
"Category": "Required" for required courses, "Optional" for elective courses.
""")
    df = pd.DataFrame(courses)
    #file becomes AI.xlsx, ACS.xlsx...
    df.to_excel(f"output/{short}.xlsx", index=False)
    print(f"  Saved {short}.xlsx")


#
# ELECTIVE.xlsx
# collects all optional courses across all 5 specializations
#seen list to avoid duplicates

print("Building Elective.xlsx...")
electives = []
seen = []

for short in spec_names:

    df = pd.read_excel(f"output/{short}.xlsx")
    for i, row in df.iterrows():
        code = row["Course Code"]

        if row["Category"] == "Optional" and code not in seen:
            seen.append(code)
            electives.append({
                "Course Code": code,
                "Course Title": row["Course Title"],
                "Course Credits": row["Course Credits"],
                "Prerequisites": row["Prerequisites"],
                "Category": "elective"
            })

#two free electives from the flowchart
electives.append({"Course Code": "Free Elective 1", "Course Title": "Free Elective",
                   "Course Credits": 3, "Prerequisites": "NONE", "Category": "elective"})
electives.append({"Course Code": "Free Elective 2", "Course Title": "Free Elective",
                   "Course Credits": 3, "Prerequisites": "NONE", "Category": "elective"})

df = pd.DataFrame(electives)
df.to_excel("output/Elective.xlsx", index=False)
print("  Saved Elective.xlsx")



# MINOR.xlsx


print("Creating Minor.xlsx...")
minor = []
for i in range(1, 6):
    minor.append({
        "Course Code": f"course{i}",
        "Course Title": "EMPTY",
        "Course Credits": 3,
        "Prerequisites": "NONE",
        "Category": "Minor"
    })

df = pd.DataFrame(minor)
df.to_excel("output/Minor.xlsx", index=False)
print("  Saved Minor.xlsx")