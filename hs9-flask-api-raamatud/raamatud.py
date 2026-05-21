import os
import json
import requests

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


def blob_alla_laadimine_baidid(faili_nimi):
    ensure_blob_container()
    blob_client = blob_service_client.get_blob_client(
        container=blob_container_name,
        blob=faili_nimi
    )

    return blob_client.download_blob().readall()


def blob_ules_laadimine_sisu(faili_nimi, sisu):
    ensure_blob_container()
    blob_client = blob_service_client.get_blob_client(
        container=blob_container_name,
        blob=faili_nimi
    )

    blob_client.upload_blob(sisu)


def blob_kustutamine(faili_nimi):
    ensure_blob_container()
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


def ensure_blob_container():
    global container_checked

    if not container_checked:
        blob_konteineri_loomine(blob_container_name)
        container_checked = True


@app.route('/raamatud', methods=['GET'])
@app.route('/raamatud/', methods=['GET'])
def raamatu_nimekiri():
    try:
        blobs = blob_raamatute_nimekiri()
        raamatud = []

        for blob in blobs:
            if blob.endswith(".txt"):
                book_id = blob.split(".")[0]
                raamatud.append(book_id)

        return {"raamatud": raamatud}, 200

    except Exception:
        return {}, 500


@app.route('/raamatud/<book_id>', methods=['GET'])
def raamatu_allatombamine(book_id):
    if not book_id.isnumeric():
        return {}, 404

    try:
        sisu = blob_alla_laadimine(f"{book_id}.txt")
        return sisu, 200, {'Content-Type': 'text/plain; charset=utf-8'}
    except Exception:
        return {}, 404


@app.route('/raamatud/<book_id>/pdf', methods=['GET'])
def raamatu_pdf_allatombamine(book_id):
    if not book_id.isnumeric():
        return {}, 404

    try:
        sisu = blob_alla_laadimine_baidid(f"{book_id}.pdf")
        return sisu, 200, {
            'Content-Type': 'application/pdf',
            'Content-Disposition': f'inline; filename="{book_id}.pdf"'
        }
    except Exception:
        return {}, 404


@app.route('/raamatud', methods=['POST'])
@app.route('/raamatud/', methods=['POST'])
def raamatu_lisamine():
    try:
        sisend = json.loads(request.data)
        book_id = str(sisend['raamatu_id'])
    except Exception:
        return {}, 400

    if not book_id.isnumeric():
        return {}, 400

    sisu = lae_raamat_gutenbergist(book_id)

    if sisu is None:
        return {}, 400

    try:
        blob_ules_laadimine_sisu(f"{book_id}.txt", sisu)
        return {
            "tulemus": "Raamatu loomine õnnestus",
            "raamatu_id": int(book_id)
        }, 201
    except Exception:
        return {
            "viga": "Raamat on juba olemas või midagi läks valesti"
        }, 409


@app.route('/raamatud/<book_id>', methods=['DELETE'])
def raamatu_kustutamine(book_id):
    if not book_id.isnumeric():
        return {}, 400

    try:
        blob_kustutamine(f"{book_id}.txt")
        return {}, 204
    except Exception:
        return {}, 404


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')
