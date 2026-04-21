import pandas as pd
from neo4j import GraphDatabase

# connect to neo4j
driver = GraphDatabase.driver("bolt://localhost:7687", auth=("neo4j", "123456789"))

def run(query, **params):
    with driver.session() as session:
        return session.run(query, **params).data()


# delete everything before we start
run("MATCH (n) DETACH DELETE n")
print("Database cleaned.")

# create the root BSCS node
run("CREATE (:Program {name: 'BSCS'})")
print("Created BSCS node.")

# create 6 categories and connect them to BSCS
categories = ["Mathematics", "ComputerScience", "ScienceEngineering", "GenEd", "Electives", "Minor"]
for cat in categories:
    run("""
        MATCH (root:Program {name: 'BSCS'})
        CREATE (root)-[:HAS_CATEGORY]->(:Category {name: $name})
    """, name=cat)
print("Created 6 categories.")


# MATHEMATICS

df = pd.read_excel("output/Mathematics.xlsx")
for i, row in df.iterrows():
    code = row["Course Code"]
    title = row["Course Title"]
    credits = int(row["Course Credits"])
    prereqs = row["Prerequisites"]

    run("""
        MATCH (cat:Category {name: 'Mathematics'})
        CREATE (cat)-[:CONTAINS_COURSE]->(:Course:Mathematics {
            code: $code, title: $title, credits: $credits
        })
    """, code=code, title=title, credits=credits)

    if prereqs != "NONE":
        run("MATCH (c:Course {code: $code}) SET c.prerequisites = $p",
            code=code, p=prereqs)

print("Loaded Mathematics.")


# SCIENCE & ENGINEERING

run("""
    MATCH (cat:Category {name: 'ScienceEngineering'})
    CREATE (cat)-[:HAS_SUBCATEGORY]->(:SubCategory {name: 'Science'})
""")
run("""
    MATCH (cat:Category {name: 'ScienceEngineering'})
    CREATE (cat)-[:HAS_SUBCATEGORY]->(:SubCategory {name: 'Engineering'})
""")

df = pd.read_excel("output/ScienceEngineering.xlsx")
for i, row in df.iterrows():
    code = row["Course Code"]
    title = row["Course Title"]
    credits = int(row["Course Credits"])
    prereqs = row["Prerequisites"]
    category = row["Category"]

    run("""
        MATCH (sub:SubCategory {name: $category})
        CREATE (sub)-[:CONTAINS_COURSE]->(:Course:ScienceEngineering {
            code: $code, title: $title, credits: $credits
        })
    """, category=category, code=code, title=title, credits=credits)

    if prereqs != "NONE":
        run("MATCH (c:Course {code: $code}) SET c.prerequisites = $p",
            code=code, p=prereqs)

print("Loaded ScienceEngineering.")


# COMPUTER SCIENCE-

run("""
    MATCH (cat:Category {name: 'ComputerScience'})
    CREATE (cat)-[:HAS_SUBCATEGORY]->(:SubCategory {name: 'Required'})
""")
run("""
    MATCH (cat:Category {name: 'ComputerScience'})
    CREATE (cat)-[:HAS_SUBCATEGORY]->(:SubCategory {name: 'Specializations'})
""")
run("""
    MATCH (cat:Category {name: 'ComputerScience'})
    CREATE (cat)-[:HAS_SUBCATEGORY]->(:SubCategory {name: 'ComputingElective'})
""")

run("MATCH (s:SubCategory {name: 'Specializations'}) CREATE (s)-[:HAS_SPECIALIZATION]->(:Specialization {name: 'AI', fullName: 'Artificial Intelligence'})")
run("MATCH (s:SubCategory {name: 'Specializations'}) CREATE (s)-[:HAS_SPECIALIZATION]->(:Specialization {name: 'ACS', fullName: 'Advanced Computer Science'})")
run("MATCH (s:SubCategory {name: 'Specializations'}) CREATE (s)-[:HAS_SPECIALIZATION]->(:Specialization {name: 'BDA', fullName: 'Big Data Analytics'})")
run("MATCH (s:SubCategory {name: 'Specializations'}) CREATE (s)-[:HAS_SPECIALIZATION]->(:Specialization {name: 'CSys', fullName: 'Computer Systems'})")
run("MATCH (s:SubCategory {name: 'Specializations'}) CREATE (s)-[:HAS_SPECIALIZATION]->(:Specialization {name: 'SE', fullName: 'Software Engineering'})")

specs = ["AI", "ACS", "BDA", "CSys", "SE"]
for spec in specs:
    run("""
        MATCH (sp:Specialization {name: $spec})
        CREATE (sp)-[:HAS_SUBCATEGORY]->(:SpecSub {name: 'Required', parent: $spec})
    """, spec=spec)
    run("""
        MATCH (sp:Specialization {name: $spec})
        CREATE (sp)-[:HAS_SUBCATEGORY]->(:SpecSub {name: 'Optional', parent: $spec})
    """, spec=spec)

# load CS Required and Computing Elective courses
df = pd.read_excel("output/ComputerScience.xlsx")
for i, row in df.iterrows():
    code = row["Course Code"]
    title = row["Course Title"]
    credits = int(row["Course Credits"])
    prereqs = row["Prerequisites"]
    category = row["Category"]

    if category == "Required":
        run("""
            MATCH (s:SubCategory {name: 'Required'})<-[:HAS_SUBCATEGORY]-(:Category {name: 'ComputerScience'})
            MERGE (c:Course:CS {code: $code})
            ON CREATE SET c.title = $title, c.credits = $credits
            MERGE (s)-[:CONTAINS_COURSE]->(c)
        """, code=code, title=title, credits=credits)

    elif category == "Computing elective":
        run("""
            MATCH (s:SubCategory {name: 'ComputingElective'})
            CREATE (s)-[:CONTAINS_COURSE]->(:Course:CS {
                code: $code, title: $title, credits: $credits
            })
        """, code=code, title=title, credits=credits)

    if prereqs != "NONE":
        run("MATCH (c:Course {code: $code}) SET c.prerequisites = $p",
            code=code, p=prereqs)

# load each specialization file
spec_files = ["AI", "ACS", "BDA", "CSys", "SE"]
for spec in spec_files:
    df = pd.read_excel(f"output/{spec}.xlsx")
    for i, row in df.iterrows():
        code = row["Course Code"]
        title = row["Course Title"]
        credits = int(row["Course Credits"])
        prereqs = row["Prerequisites"]
        category = row["Category"]

        run("""
            MATCH (ss:SpecSub {name: $category, parent: $spec})
            MERGE (c:Course:CS {code: $code})
            ON CREATE SET c.title = $title, c.credits = $credits
            MERGE (ss)-[:CONTAINS_COURSE]->(c)
        """, code=code, title=title, credits=credits, category=category, spec=spec)

        if prereqs != "NONE":
            run("MATCH (c:Course {code: $code}) SET c.prerequisites = $p",
                code=code, p=prereqs)

print("Loaded ComputerScience.")


# GENED
df = pd.read_excel("output/GenEd.xlsx")

# create subcategory nodes
created = []
for i, row in df.iterrows():
    cat = row["Category"]
    if cat.startswith("GenEd_") and cat not in created:
        created.append(cat)
        display = cat.replace("GenEd_", "")
        run("""
            MATCH (g:Category {name: 'GenEd'})
            CREATE (g)-[:HAS_SUBCATEGORY]->(:SubCategory {name: $name, displayName: $display})
        """, name=cat, display=display)

# create course nodes
for i, row in df.iterrows():
    code = row["Course Code"]
    title = row["Course Title"]
    credits = int(row["Course Credits"])
    prereqs = row["Prerequisites"]
    cat = row["Category"]

    if cat == "GenEd":
        run("""
            MATCH (g:Category {name: 'GenEd'})
            CREATE (g)-[:CONTAINS_COURSE]->(:Course:GenEd {
                code: $code, title: $title, credits: $credits
            })
        """, code=code, title=title, credits=credits)
    else:
        run("""
            MATCH (sub:SubCategory {name: $cat})
            CREATE (sub)-[:CONTAINS_COURSE]->(:Course:GenEd {
                code: $code, title: $title, credits: $credits
            })
        """, cat=cat, code=code, title=title, credits=credits)

    if prereqs != "NONE":
        run("MATCH (c:Course {code: $code}) SET c.prerequisites = $p",
            code=code, p=str(prereqs))

print("Loaded GenEd.")


# ELECTIVES

df = pd.read_excel("output/Elective.xlsx")
for i, row in df.iterrows():
    code = row["Course Code"]
    title = row["Course Title"]
    credits = int(row["Course Credits"])
    prereqs = row["Prerequisites"]

    run("""
        MATCH (cat:Category {name: 'Electives'})
        MERGE (c:Course {code: $code})
        ON CREATE SET c.title = $title, c.credits = $credits
        MERGE (cat)-[:CONTAINS_COURSE]->(c)
    """, code=code, title=title, credits=credits)

    if prereqs != "NONE":
        run("MATCH (c:Course {code: $code}) SET c.prerequisites = $p",
            code=code, p=prereqs)

print("Loaded Electives.")


# MINOR

run("MATCH (m:Category {name: 'Minor'}) CREATE (m)-[:HAS_MINOR]->(:Minor {name: 'BusinessAdministration'})")
run("MATCH (m:Category {name: 'Minor'}) CREATE (m)-[:HAS_MINOR]->(:Minor {name: 'GeneralEngineering'})")
run("MATCH (m:Category {name: 'Minor'}) CREATE (m)-[:HAS_MINOR]->(:Minor {name: 'CommunicationStudies'})")

df = pd.read_excel("output/Minor.xlsx")
minors = ["BusinessAdministration", "GeneralEngineering", "CommunicationStudies"]

for minor in minors:
    for i, row in df.iterrows():
        name = row["Course Code"]

        run("""
            MATCH (mn:Minor {name: $minor})
            CREATE (mn)-[:CONTAINS_COURSE]->(:Course:MinorCourse {name: $name})
        """, minor=minor, name=name)

print("Created Minors.")


driver.close()
print("\nGraph created successfully!")