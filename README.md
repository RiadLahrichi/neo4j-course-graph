# Neo4j Course Graph Database

Turns the Al Akhawayn BSCS course flowchart PDF into a queryable Neo4j graph. The pipeline has three stages: convert PDF pages to images, extract structured course data from those images using GPT-4.1 vision, then load everything into Neo4j.

The end result is a graph with 80+ course nodes and 100+ relationships covering the full BSCS curriculum — prerequisites, specializations, minors, GenEd blocks, all of it.
![Neo4j graph browser — 125 nodes](graph.png)

---

## Why a graph database

A relational table can store courses and prerequisites, but traversing chains like "what do I need before I can take CSC 3374, and what do those require" gets ugly fast with SQL joins. In Neo4j that's one Cypher query. The prerequisite structure of a degree plan is genuinely a graph problem.

---

## Pipeline

```
PDF
 └─► pdf_to_image.py     converts each page to PNG at 250 DPI (PyMuPDF)
      └─► extract.py      sends each image to GPT-4.1 vision with a structured prompt
                          gets back JSON, saves as Excel files in output/
           └─► buildGraph.py   reads the Excel files, creates nodes and relationships in Neo4j
```

### Output Excel files (from extract.py)
- `Mathematics.xlsx` — 5 math courses
- `ComputerScience.xlsx` — core CS courses + computing elective
- `ScienceEngineering.xlsx` — PHY, BIO/CHE, EGR courses
- `GenEd.xlsx` — all 30 SCH general education courses across 6 subcategories
- `AI.xlsx`, `ACS.xlsx`, `BDA.xlsx`, `CSys.xlsx`, `SE.xlsx` — specialization courses
- `Elective.xlsx` — elective pool built from optional specialization courses
- `Minor.xlsx` — minor course placeholders

---

## Graph Structure

```
(BSCS)
 ├──► (Mathematics) ──► course nodes
 ├──► (ComputerScience)
 │     ├──► (Required) ──► course nodes
 │     ├──► (Specializations)
 │     │     ├──► (BDA) ──► (Required) / (Optional) ──► course nodes
 │     │     ├──► (AI)
 │     │     ├──► (ACS)
 │     │     ├──► (CSys)
 │     │     └──► (SE)
 │     └──► (ComputingElective) ──► course nodes
 ├──► (ScienceEngineering)
 │     ├──► (Science) ──► course nodes
 │     └──► (Engineering) ──► course nodes
 ├──► (GenEd)
 │     ├──► (SocialSciences) ──► course nodes
 │     ├──► (Humanities) ──► course nodes
 │     └──► ... other subcategories
 ├──► (Electives) ──► course nodes
 └──► (Minor)
       ├──► (BusinessAdministration) ──► course nodes
       ├──► (GeneralEngineering) ──► course nodes
       └──► (CommunicationStudies) ──► course nodes
```

---

## Running it

### Requirements
```bash
pip install pymupdf openai pandas openpyxl neo4j
```

You also need Neo4j running locally on `bolt://localhost:7687`.

### Set your OpenAI key
```bash
export OPENAI_API_KEY=your-key-here
```

### Run the pipeline
```bash
# Step 1 — convert PDF to images
python pdf_to_image.py

# Step 2 — extract course data into Excel files
python extract.py

# Step 3 — load into Neo4j
python buildGraph.py
```

---

## Sample Cypher queries

Find all courses with "computer" in the title:
```cypher
MATCH (c:Course)
WHERE toLower(c.title) CONTAINS 'computer'
RETURN c.code, c.title
```

Get prerequisites for a specialization course:
```cypher
MATCH (c:Course {code: 'CSC 3331'})
RETURN c.code, c.title, c.prerequisites
```

List all art courses with their prerequisites:
```cypher
MATCH (sub:SubCategory)-[:CONTAINS_COURSE]->(c:Course:GenEd)
WHERE sub.displayName = 'ArtAppreciation'
RETURN c.code, c.title, c.prerequisites
```

List courses available in Business Administration minor:
```cypher
MATCH (m:Minor {name: 'BusinessAdministration'})-[:CONTAINS_COURSE]->(c)
RETURN c.name
```

---

## challenges

The OCR part was trickier than expected. The PDF is a visual flowchart — not a text document — so standard PDF text extraction gives nothing useful. Converting to images first and sending to GPT-4.1 vision worked, but the prompts needed to be very specific about which area of the flowchart to extract. Getting the prerequisite relationships right required listing expected course codes explicitly in the prompt, otherwise the model would miss some arrows.

The graph loading also had some `MERGE` vs `CREATE` decisions — some courses appear in multiple specializations (like CSC 3309 showing up in both AI and ACS), so those needed `MERGE` to avoid duplicate nodes with separate relationships pointing to the same course.

---

Built for CSC3331 — Introduction to Big Data Environment and Applications  
Al Akhawayn University in Ifrane
