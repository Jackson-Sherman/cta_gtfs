import sqlite3
import json
import csv

CON = sqlite3.connect("src/gtfs.db")                                           
CON.row_factory = sqlite3.Row
CUR = CON.cursor()

with open("src/config.json", "r") as file:
    CONFIG = json.load(file)

def cast(gtfs_type, value):
    sql_type = CONFIG["gtfs_to_sql_data_type"].get(gtfs_type, "TEXT")

    if sql_type == "NULL": return None
    if sql_type == "INTEGER": return int(value)
    if sql_type == "REAL": return float(value)
    return str(value)

def get_dag():
    try:
        with open("src/dag.json", "r") as file:
            return json.load(file)
    except FileNotFoundError:
        pass

    output = []
    data = CONFIG["tables"]
    names = tuple(data.keys())
    
    refers = lambda n: [i for i,_ in data[n]["foreign_ids"].values()]
    graph = {n: refers(n) for n in names}

    output = []

    U = 0
    T = 1
    P = 2

    marks = [list(names)[::-1], [], []]

    def visit(node):
        if node in marks[P]:
            return True
        if node in marks[T]:
            return False
        marks[T].append(node)
        marks[U].remove(node)

        for prox in graph[node]:
            if prox != node:
                if not visit(prox):
                    return False

        marks[P].append(node)
        marks[T].remove(node)

        output.insert(0, node)

        return True

    while len(marks[P]) < len(names):
        curr = marks[U][0]
        if not visit(curr):
            print("multi-table foreign-key dependency cylce found")
            return None

    with open("src/dag.json", "w") as file:
        json.dump(output[::-1], file, indent=4)

    return output[::-1]

def create_table(name):
    assert name in CONFIG["tables"]

    vals = CONFIG["tables"][name]
    CUR.execute(f'DROP TABLE IF EXISTS {name}')

    pks = vals["primary_keys"]

    column_defs = []

    for k,v in vals["data_types"].items():
        cd = f'{k} {CONFIG["gtfs_to_sql_data_type"][v]}'
        if k not in vals["nullable"]:
            cd += " NOT NULL"
        if k in vals["foreign_ids"]:
            ftable, fcolname = vals["foreign_ids"][k]
            cd += f' REFERENCES {ftable} ({fcolname})'
        column_defs.append(cd)

    table_contraints = f''',
        PRIMARY KEY ({", ".join(pks)})''' if pks else ''

    CUR.execute(f'''
    CREATE TABLE {name}(
        {""",
        """.join(column_defs)}{table_contraints}
    ) WITHOUT ROWID;
    ''')

def insert_values(name):
    assert name in CONFIG["tables"]

    with open(f'gtfs/{name}.txt', 'r') as file:
        reader = csv.reader(file, dialect='excel')

        colnames = tuple(next(reader))

        index_dt = lambda i: CONFIG["tables"][name]["data_types"][colnames[i]]

        date_indecies = \
            {i for i in range(len(colnames)) if index_dt(i) == "Date"}

        is_date = lambda i: i in date_indecies

        date_converter = lambda txt: f'{txt[:4]}-{txt[4:6]}-{txt[6:]}'

        process_each = lambda i, v: (date_converter(v) if is_date(i) else v) \
            if v else None

        process_row = lambda r: [process_each(i, v) for i,v in enumerate(r)]
        
        CUR.executemany(f'''
        INSERT INTO {name}(
        {", ".join(colnames)}
        )
        VALUES ({", ".join("?" * len(colnames))});
        ''', map(process_row, reader))

def make_db_tables():
    dag = get_dag()
    print("creating tables")
    for name in dag:
        create_table(name)
    print("inserting tables")
    for i, name in enumerate(dag):
        print(f"  {i:>2} {name}")
        insert_values(name)
    print("done")

make_db_tables()

CON.commit()
CON.close()