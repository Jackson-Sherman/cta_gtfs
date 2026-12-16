import requests
from bs4 import BeautifulSoup
from zipfile import ZipFile
from io import BytesIO
import json
import re
import os

URL = "https://www.transitchicago.com/downloads/sch_data/"

with open("src/config.json", "r") as file:
    CONFIG = json.load(file)

def load(name, mydt):
    def possibly_headers():
        i = name[::-1].find('.')
        part = name[::-1][i+1:][::-1].lower()
        if part in CONFIG and "headers" in CONFIG[part]:
            return CONFIG[part]["headers"]
        return None
    url = URL + name
    req = requests.get(url)
    print(f"starting to download {name}")
    if not req:
        print(f"Error loading page, status code: {req.status_code}")
        return None
    if name[-4:].lower() == ".zip":
        with ZipFile(BytesIO(req.content)) as zip_file:
            zip_file.extractall("gtfs")
    else:
        with open(f"gtfs/{name.lower()}", "wb") as file:
            ph = possibly_headers()
            if ph is not None:
                file.write(",".join(ph).encode("utf-8") + b"\n")
            file.write(req.content)

        # to adjust a bug in the code on CTA's end:
        if mydt == {'date': '2026-08-06', 'time': '20:23'}:
            BOUNDS = (13684, 13890) # range style, excluding last row
            tempfp = ".temp.txt"
            while os.path.isfile(tempfp): tempfp = '.x' + tempfp[1:]
            with open(f"gtfs/{name.lower()}", "r") as og:
                with open(tempfp, "w") as temp:
                    temp.write(og.read())

            with open(f"gtfs/{name.lower()}", "w") as og:
                with open(tempfp, "r") as temp:
                    lines = temp.readlines()

                og.writelines(lines[:BOUNDS[0]])
                og.writelines(lines[BOUNDS[1]:])

            os.remove(tempfp)

    print(f"done downloading {name}")

def text_to_gtfs_dt(text):
    mat = re.match(r"^ {0,2}(1?\d)/([123]?\d)/(\d+) " + \
                   r"([ 1]\d):([0-6]\d) ([AP])M  *[1-9]\d* $",
                   text)
    date = "{2:0>4}-{0:0>2}-{1:0>2}".format(*mat.groups())

    hour = int(mat.group(4))
    if hour == 12 and mat.group(6) == "A":
        hour = 0
    elif hour != 12 and mat.group(6) == "P":
        hour += 12

    return {
        "date": f"{date}",
        "time": f"{hour:0>2}:{mat.group(5):0>2}"
    }

def check_if_needed_and_run():
    result = requests.get(URL)
    assert result

    pre = BeautifulSoup(result.content, 'html.parser').html.body.pre
    defaults = {
        "CTA_STOP_XFERS.txt": {"date": "","time": ""},
        "google_transit.zip": {"date": "","time": ""}
    }
    try:
        with open("gtfs/timestamps.json", "r") as file:
            dts = json.load(file)

        for name, vals in defaults.items():
            assert name in dts
            for k in vals.keys():
                assert k in dts[name]
    except (FileNotFoundError, json.decoder.JSONDecodeError, AssertionError):
        dts = defaults.copy()
        with open("gtfs/timestamps.json", "w") as file:
            json.dump(dts, file, indent=4)

    for name, vals in dts.items():
        a = pre.find(href=f"/downloads/sch_data/{name}")
        
        txt = str(a.previous_sibling)
        mydt = text_to_gtfs_dt(txt)
        
        if vals == mydt:
            stamp = txt[:txt.find('M')+1]
            print(f"{name} data is up to date and "+ \
                  f"was last modified by CTA at {stamp}")
        else:
            load(name, mydt)
            with open("gtfs/timestamps.json", "r") as file:
                cur = json.load(file)
            updated = {k: (mydt if k == name else v) for k,v in cur.items()}
            with open("gtfs/timestamps.json", "w") as file:
                json.dump(updated, file, indent=4)

if __name__ == "__main__":
    check_if_needed_and_run()