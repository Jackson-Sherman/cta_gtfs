import requests
from bs4 import BeautifulSoup
from zipfile import ZipFile
from io import BytesIO
import json
import re

def load():
    url = "https://www.transitchicago.com/downloads/sch_data/google_transit.zip"
    req = requests.get(url)
    print("starting download")
    try:
        with open("src/config.json", "r") as file:
            names = json.load(file)["tables"]
            if len(names) < 1:
                raise FileNotFoundError
            names = [n + ".txt" for n in names]
    except:
        names = None
    if req:
        with ZipFile(BytesIO(req.content)) as zip_file:
            zip_file.extractall("gtfs", members=names)
            print("Files extracted successfully")
        print("done downloading")
    else:
        print(f"Error loading page, status code: {req.status_code}")

def text_to_gtfs_dt(text):
    mat = re.match(r"^ ?([ 1]\d)/([123]?\d)/(\d+) " + \
                   r"([ 1]\d):([0-6]\d) ([AP])M  *[1-9]\d* $",
                   text)
    date = "{2:0>4}{0:0>2}{1:0>2}".format(*mat.groups())

    hour = int(mat.group(4))
    if hour == 12 and mat.group(6) == "A":
        hour = 0
    elif hour != 12 and mat.group(6) == "P":
        hour += 12

    return f"{date},{hour:0>2}:{mat.group(5):0>2}"

def check_if_needed_and_run():

    result = requests.get("https://www.transitchicago.com/downloads/sch_data/")
    assert result

    pre = BeautifulSoup(result.content, 'html.parser').html.body.pre
    a = pre.find(href="/downloads/sch_data/google_transit.zip")
    
    txt = str(a.previous_sibling)
    mydt = text_to_gtfs_dt(txt)

    try:
        file = open("gtfs/timestamp.txt", "r")
        ts = file.read().split('\n')[1]
        
        if ts != mydt:
            file.close()
            raise FileNotFoundError
        else:
            stamp = txt[:txt.find('M')+1]
            print(f"Data is up to date and was last modified at {stamp}")
            file.close()
    except:
        file = open("gtfs/timestamp.txt", "w")
        file.write(f"date,time\n{mydt}\n")
        file.close()
        load()

if __name__ == "__main__":
    check_if_needed_and_run()