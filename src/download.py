import requests
from bs4 import BeautifulSoup
from zipfile import ZipFile
from io import BytesIO
import json

# DATE_PATT = re.compile(r"^ ?([ 1]\d)/([123]?\d)/(\d+) ([ 1]\d):([0-6]\d) ([AP])M * [0]")

RES = requests.get("https://www.transitchicago.com/downloads/sch_data/")
assert RES

i = RES.content.find(b'<pre>') + 5
j = RES.content.find(b'</pre>', i)

pre = BeautifulSoup(RES.content, 'html.parser').html.body.pre
# print(soup.prettify())
txt = str(pre.find(href="/downloads/sch_data/google_transit.zip").previous_sibling)


def load():
    url = "https://www.transitchicago.com/downloads/sch_data/google_transit.zip"
    req = requests.get(url)
    print("starting download")
    try:
        with open("src/config.json", "r") as file:
            names = json.load(file)["desired_files_from_zip"]
            if len(names) < 1:
                raise FileNotFoundError
    except:
        names = None
    if req:
        with ZipFile(BytesIO(req.content)) as zip_file:
            zip_file.extractall("gtfs", members=names)
            print("Files extracted successfully")
        print("done downloading")
    else:
        print(f"Error loading page, status code: {req.status_code}")
try:
    file = open("gtfs/timestamp.txt", "r")
    ts = file.read()
    if ts != txt:
        file.close()
        raise FileNotFoundError
    else:
        print(f"Data is up to date and was last modified at {ts[:ts.find('M')+1]}")
        file.close()
except FileNotFoundError:
    file = open("gtfs/timestamp.txt", "w")
    file.write(txt)
    file.close()
    load()