import string
import os
import json
import requests

from flask import Flask, request
from azure.storage.blob import BlobServiceClient

app = Flask(__name__)

# Azure globaalsed muutujad
blob_service_client = None
blob_container_name = None

# Azure Python meetodid

def blob_konteineri_loomine(konteineri_nimi):
    global blob_service_client
    container_client = blob_service_client.get_container_client(container=konteineri_nimi)

    if not container_client.exists():
        blob_service_client.create_container(konteineri_nimi)


def blob_raamatute_nimekiri():
    global blob_service_client, blob_container_name
    container_client = blob_service_client.get_container_client(container=blob_container_name)

    blobs = []
    for blob in container_client.list_blobs():
        blobs.append(blob.name)
    return blobs

def blob_alla_laadimine(faili_nimi):
    global blob_service_client, blob_container_name

    blob_client = blob_service_client.get_blob_client(
        container=blob_container_name,
        blob=faili_nimi
    )

    faili_sisu = blob_client.download_blob().content_as_text()
    return faili_sisu

def blob_ules_laadimine_sisu(faili_nimi, sisu):
    global blob_service_client, blob_container_name

    blob_client = blob_service_client.get_blob_client(
        container=blob_container_name,
        blob=faili_nimi
    )

    blob_client.upload_blob(sisu)

def blob_kustutamine(faili_nimi):
    global blob_service_client, blob_container_name

    blob_client = blob_service_client.get_blob_client(
        container=blob_container_name,
        blob=faili_nimi
    )

    blob_client.delete_blob()

def lae_raamat_gutenbergist(book_id):
    url = f"https://www.gutenberg.org/cache/epub/{book_id}/pg{book_id}.txt"
    response = requests.get(url)

    if response.status_code != 200:
        return None

    return response.text

# RESTful API-d
@app.route('/raamatud', methods = ['GET'])
def raamatu_nimekiri():
    try:
        blobs = blob_raamatute_nimekiri()
        raamatud = []
        for blob in blobs:
            if blob.endswith(".txt"):
                book_id = blob.split(".")[0]
                raamatud.append(book_id)
        return ({ "raamatud": raamatud }, 200)

    except Exception:
        return ({}, 500)

@app.route('/raamatud/<book_id>', methods = ['GET'])
def raamatu_allatombamine(book_id):
    if not book_id.isnumeric():
        return ({}, 404)

    try:
        sisu = blob_alla_laadimine(f"{book_id}.txt")
        return (sisu, 200, {'Content-Type': 'text/plain; charset=utf-8'})

    except Exception:
        return ({}, 404)

@app.route('/raamatud/<book_id>', methods = ['DELETE'])
def raamatu_kustutamine(book_id):
    if not book_id.isnumeric():
        return ({}, 404)

    try:
        blob_kustutamine(f"{book_id}.txt")
        return({}, 204)

    except Exception:
        return ({}, 404)

@app.route('/raamatud', methods = ['POST'])
def raamatu_lisamine():
    try:
        sisend = json.loads(request.data)
        book_id = str(sisend['raamatu_id'])

    except Exception:
        return ({}, 404)

    if not book_id.isnumeric():
        return ({}, 404)

    sisu = lae_raamat_gutenbergist(book_id)

    if sisu is None:
        return ({}, 404)

    try:
        blob_ules_laadimine_sisu(f"{book_id}.txt", sisu)
        return ({
            "tulemus": "Raamatu loomine õnnestus",
            "raamatu_id": int(book_id)
        }, 201)

    except Exception:
        return ({
            "viga": "Raamat on olemas või midagi läks valesti"
        }, 404)

@app.route('/raamatu_otsing', methods = ['POST'])
def raamatust_sone_otsimine():
    try:
        sisend = json.loads(request.data)
        sone = sisend['sone']
        raamatu_id = str(sisend['raamatu_id'])

    except Exception:
        return ({}, 404)

    if not raamatu_id.isnumeric() or not isinstance(sone, str):
        return ({}, 404)

    try:
        sisu = blob_alla_laadimine(f"{raamatu_id}.txt")
    except Exception:
        return ({}, 404)

    luger = 0
    otsi = sone.lower()

    for rida in sisu.splitlines():
        rida = rida.translate(str.maketrans('', '', string.punctuation))
        sonad = rida.lower().split()

        for s in sonad:
            if s == otsi:
                luger += 1

    return ({
        "raamatu_id": raamatu_id,
        "sone": sone,
        "leitud": luger
    }, 200)

# Peameetod
if __name__ == '__main__':
    # Azure rakendus
    blob_connection_string = os.getenv('AzureWebJobsStorage', 'UseDevelopmentStorage=true')

    blob_service_client = BlobServiceClient.from_connection_string(blob_connection_string)
    blob_container_name = os.getenv('blob_container_name', 'raamatud')

    blob_konteineri_loomine(blob_container_name)

    app.run(debug = True)
