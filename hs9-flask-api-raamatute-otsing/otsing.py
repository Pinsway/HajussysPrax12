import os
import json
import string

from flask import Flask, request
from azure.storage.blob import BlobServiceClient
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

LOCAL_STORAGE_CONNECTION_STRING = "UseDevelopmentStorage=true"

# Azure App Service'is ja Functionis kasutatakse samu seadistuste nimesid.
blob_connection_string = os.getenv("AzureWebJobsStorage", LOCAL_STORAGE_CONNECTION_STRING)
blob_container_name = os.getenv("blob_container_name", "raamatud")

blob_service_client = BlobServiceClient.from_connection_string(blob_connection_string)
container_checked = False


def blob_konteineri_loomine(konteineri_nimi):
    container_client = blob_service_client.get_container_client(container=konteineri_nimi)

    if not container_client.exists():
        blob_service_client.create_container(konteineri_nimi)


def blob_raamatute_nimekiri():
    ensure_blob_container()
    container_client = blob_service_client.get_container_client(container=blob_container_name)

    blobs = []
    for blob in container_client.list_blobs():
        blobs.append(blob.name)

    return blobs


def blob_alla_laadimine(faili_nimi):
    ensure_blob_container()
    blob_client = blob_service_client.get_blob_client(
        container=blob_container_name,
        blob=faili_nimi
    )

    return blob_client.download_blob().content_as_text()


def loe_sona_esinemised(sisu, otsitav_sone):
    luger = 0
    otsitav = otsitav_sone.lower()

    for rida in sisu.splitlines():
        rida = rida.translate(str.maketrans('', '', string.punctuation))
        sonad = rida.lower().split()

        for s in sonad:
            if s == otsitav:
                luger += 1

    return luger


def ensure_blob_container():
    global container_checked

    if not container_checked:
        blob_konteineri_loomine(blob_container_name)
        container_checked = True


@app.route('/raamatu_otsing/<book_id>', methods=['POST'])
def raamatust_sone_otsimine(book_id):
    if not book_id.isnumeric():
        return {}, 400

    try:
        sisend = json.loads(request.data)
        sone = sisend['sone']
    except Exception:
        return {}, 400

    if not isinstance(sone, str):
        return {}, 400

    try:
        sisu = blob_alla_laadimine(f"{book_id}.txt")
    except Exception:
        return {}, 404

    leitud = loe_sona_esinemised(sisu, sone)

    return {
        "raamatu_id": book_id,
        "sone": sone,
        "leitud": leitud
    }, 200


@app.route('/raamatu_otsing', methods=['POST'])
@app.route('/raamatu_otsing/', methods=['POST'])
def koigist_raamatutest_sone_otsimine():
    try:
        sisend = json.loads(request.data)
        sone = sisend['sone']
    except Exception:
        return {}, 400

    if not isinstance(sone, str):
        return {}, 400

    try:
        blobs = blob_raamatute_nimekiri()
    except Exception:
        return {}, 500

    tulemused = []

    for blob in blobs:
        if not blob.endswith(".txt"):
            continue

        try:
            sisu = blob_alla_laadimine(blob)
            leitud = loe_sona_esinemised(sisu, sone)

            if leitud > 0:
                raamatu_id = blob.split(".")[0]
                tulemused.append({
                    "raamatu_id": int(raamatu_id),
                    "leitud": leitud
                })
        except Exception:
            continue

    return {
        "sone": sone,
        "tulemused": tulemused
    }, 200


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
