import requests
from bs4 import BeautifulSoup
from zipfile import ZipFile
from io import BytesIO
import json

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

def check_if_needed_and_run():

    result = requests.get("https://www.transitchicago.com/downloads/sch_data/")
    assert result

    pre = BeautifulSoup(result.content, 'html.parser').html.body.pre
    a = pre.find(href="/downloads/sch_data/google_transit.zip")
    
    txt = str(a.previous_sibling)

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

if __name__ == "__main__":
    check_if_needed_and_run()