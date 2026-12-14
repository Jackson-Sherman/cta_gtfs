import requests
from bs4 import BeautifulSoup
import datetime as dt
import re
import zipfile 

# DATE_PATT = re.compile(r"^ ?([ 1]\d)/([123]?\d)/(\d+) ([ 1]\d):([0-6]\d) ([AP])M * [0]")

RES = requests.get("https://www.transitchicago.com/downloads/sch_data/")
assert RES

i = RES.content.find(b'<pre>') + 5
j = RES.content.find(b'</pre>', i)

pre = BeautifulSoup(RES.content, 'html.parser').html.body.pre
# print(soup.prettify())
txt = str(pre.find_all(href="/downloads/sch_data/google_transit.zip").previous_sibling)


def load():
    pass

try:
    file = open("src/timestamp.txt", "r")
    if file.read() != txt:
        file.close()
        raise FileNotFoundError
    file.close()
except FileNotFoundError:
    file = open("src/timestamp.txt", "w")
    file.write(txt)
    file.close()
    load()